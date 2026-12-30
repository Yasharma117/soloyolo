// connectord: logs into each messaging network as you and writes everything into one local
// SQLite store.
//
//	connectord [--data DIR]                      JSON-RPC 2.0 on stdin/stdout, for a UI
//	connectord [--data DIR] link [--phone N]     link WhatsApp, then keep syncing
//	connectord [--data DIR] link --network telegram --phone N
//	                                             sign in to Telegram (asks for the code on stdin)
//	connectord [--data DIR] sync                 keep every linked account syncing
//	connectord hub --root DIR [--listen ADDR]    receive connectors over SCP/1 and keep one store per person
//	connectord [--data DIR] logout --network N   unlink that network's accounts and wipe their keys here
//	connectord keyservice --key FILE [--new-key] [--listen ADDR] [--allow IPS] [--tls-cert F --tls-key F]
//	                                             hold the master key that seals other machines' account keys
//
// With SOLOYOLO_KEY_SERVICE set, account keys (WhatsApp's device store, Telegram's session) live in memory and
// reach the disk only sealed under a data key that service wraps (internal/seal, docs/DEPLOY.md).
//
// With --server URL, link and sync (and RPC mode) run as a connector for a hub instead (docs/PROTOCOL.md): the
// events go to the hub, and this machine keeps only the accounts, the ids it has sent and an outbox. The token
// comes from SOLOYOLO_CONNECTOR_TOKEN or <data>/connector-token.
//
// Logs and status go to stderr; in RPC mode stdout is the RPC channel.
package main

import (
	"bufio"
	"context"
	"errors"
	"flag"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
	"github.com/yasharma117/soloyolo/connectord/internal/daemon"
	"github.com/yasharma117/soloyolo/connectord/internal/imessage"
	"github.com/yasharma117/soloyolo/connectord/internal/protocol"
	"github.com/yasharma117/soloyolo/connectord/internal/relay"
	"github.com/yasharma117/soloyolo/connectord/internal/seal"
	"github.com/yasharma117/soloyolo/connectord/internal/slack"
	"github.com/yasharma117/soloyolo/connectord/internal/store"
	"github.com/yasharma117/soloyolo/connectord/internal/telegram"
	"github.com/yasharma117/soloyolo/connectord/internal/whatsapp"
)

// Version is set at build time (-ldflags "-X main.Version=..."); it goes to the hub in hello.
var Version = "dev"

func main() {
	log.SetOutput(os.Stderr) // stdout is the RPC channel
	log.SetPrefix("connectord: ")
	home, _ := os.UserHomeDir()
	dataDir := flag.String("data", filepath.Join(home, ".soloyolo"), "directory for the store and per-account keys")
	server := flag.String("server", "", "run as a connector for this hub (https://host); see docs/PROTOCOL.md")
	flag.Parse()

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	if flag.Arg(0) == "hub" {
		runHub(ctx, flag.Args()[1:])
		return
	}
	if flag.Arg(0) == "keyservice" {
		runKeyService(ctx, flag.Args()[1:])
		return
	}

	if err := os.MkdirAll(*dataDir, 0o700); err != nil {
		log.Fatal(err)
	}
	reg := adapter.NewRegistry()
	reg.Register(imessage.Network, imessage.New)
	reg.Register(whatsapp.Network, whatsapp.New)
	reg.Register(slack.Network, slack.New)
	reg.Register(telegram.Network, telegram.New)

	var d *daemon.Daemon
	var st *store.Store
	var rs *relay.Store
	dbPath := filepath.Join(*dataDir, "soloyolo.db")
	if *server != "" {
		var err error
		if rs, err = relay.Open(filepath.Join(*dataDir, "relay.db")); err != nil {
			log.Fatal(err)
		}
		defer rs.Close()
		client, err := relay.NewClient(*server, connectorToken(*dataDir), Version, rs)
		if err != nil {
			log.Fatal(err)
		}
		d = daemon.New(reg, rs, *dataDir)
		d.OnStatus, d.OnAccounts = client.Status, client.Hello
		go client.Run(ctx)
		dbPath = *server
	} else {
		var err error
		if st, err = store.Open(dbPath); err != nil {
			log.Fatal(err)
		}
		defer st.Close()
		d = daemon.New(reg, st, *dataDir)
	}

	switch flag.Arg(0) {
	case "":
		if err := d.Serve(ctx, os.Stdin, os.Stdout); err != nil {
			log.Fatal(err)
		}
	case "link":
		fs := flag.NewFlagSet("link", flag.ExitOnError)
		network := fs.String("network", whatsapp.Network, "whatsapp, telegram or imessage (a Mac with Full Disk Access)")
		phone := fs.String("phone", "", "your number with country code, e.g. 919800000000. WhatsApp: "+
			"get an 8-character code to type into WhatsApp instead of scanning a QR code. "+
			"Telegram: the number Telegram sends its login code to")
		fs.Parse(flag.Args()[1:])
		var show func(adapter.LoginStep) string
		switch *network {
		case whatsapp.Network:
			show = showWhatsApp(filepath.Join(*dataDir, "pairing-code.txt"))
		case telegram.Network:
			show = showTelegram(bufio.NewReader(os.Stdin))
		case imessage.Network:
			show = showIMessage
		default:
			log.Fatalf("link: unknown network %q (whatsapp, telegram or imessage)", *network)
		}
		acct, err := d.Link(ctx, os.Stderr, *network, *phone, show)
		if err != nil {
			log.Fatalf("link: %v", err)
		}
		log.Printf("account %s linked; store %s", acct.ID, dbPath)
		go report(ctx, st, rs)
		d.Sync(ctx, os.Stderr)
	case "sync":
		go report(ctx, st, rs)
		d.Sync(ctx, os.Stderr)
	case "logout":
		fs := flag.NewFlagSet("logout", flag.ExitOnError)
		network := fs.String("network", whatsapp.Network, "whatsapp or telegram")
		fs.Parse(flag.Args()[1:])
		err := d.Logout(ctx, *network, "")
		if errors.Is(err, adapter.ErrWipedNotUnlinked) {
			log.Printf("logout: keys wiped, but %s couldn't be told: %v. Remove soloyolo on the phone: "+
				"WhatsApp, Settings, Linked devices (Telegram: Settings, Devices).", *network, err)
			os.Exit(3)
		}
		if err != nil {
			log.Fatalf("logout: %v", err)
		}
		log.Printf("logout: %s unlinked and its keys wiped", *network)
	default:
		log.Fatalf("unknown command %q (link, sync, logout, hub, keyservice, or none for JSON-RPC)", flag.Arg(0))
	}
}

// connectorToken is the token this connector shows the hub: the environment, else a file beside its data.
func connectorToken(dataDir string) string {
	if t := os.Getenv("SOLOYOLO_CONNECTOR_TOKEN"); t != "" {
		return t
	}
	raw, err := os.ReadFile(filepath.Join(dataDir, "connector-token"))
	if err != nil {
		return ""
	}
	return strings.TrimSpace(string(raw))
}

// runHub serves SCP/1 for every person folder under --root until ctx ends.
func runHub(ctx context.Context, args []string) {
	fs := flag.NewFlagSet("hub", flag.ExitOnError)
	root := fs.String("root", "/srv/soloyolo/users", "the folder with one folder per person")
	listen := fs.String("listen", "127.0.0.1:8766", "address to listen on (put TLS in front of it: Caddy)")
	fs.Parse(args)
	if fi, err := os.Stat(*root); err != nil || !fi.IsDir() {
		log.Fatalf("hub: %s is not a folder", *root)
	}
	h := protocol.NewHub(*root)
	defer h.Close()
	srv := &http.Server{Addr: *listen, Handler: h, ReadHeaderTimeout: 10 * time.Second, ReadTimeout: 2 * time.Minute}
	go func() {
		<-ctx.Done()
		shut, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		_ = srv.Shutdown(shut)
	}()
	log.Printf("hub: SCP/%d on %s for %s", protocol.Version, *listen, *root)
	if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}

func runKeyService(ctx context.Context, args []string) {
	fs := flag.NewFlagSet("keyservice", flag.ExitOnError)
	keyFile := fs.String("key", "/var/lib/soloyolo-keys/master.key", "the master key (32 bytes, hex or base64)")
	newKey := fs.Bool("new-key", false, "write a new random master key to --key and exit (refuses to overwrite)")
	listen := fs.String("listen", "127.0.0.1:8767", "address to listen on")
	allow := fs.String("allow", "", "comma-separated addresses or CIDRs allowed to call (empty: any with the token)")
	tokenFile := fs.String("token-file", "", "file holding the callers' token (else SOLOYOLO_KEY_SERVICE_TOKEN)")
	cert := fs.String("tls-cert", "", "serve TLS with this certificate (callers on other machines need https)")
	key := fs.String("tls-key", "", "and this private key")
	maxUnwraps := fs.Int("max-unwraps", 60, "unwraps allowed per minute")
	fs.Parse(args)
	if *newKey {
		if err := seal.NewMasterKey(*keyFile); err != nil {
			log.Fatalf("keyservice: %v", err)
		}
		log.Printf("keyservice: new master key in %s. Back it up somewhere offline: without it every sealed key is lost.", *keyFile)
		return
	}
	master, err := seal.ReadMasterKey(*keyFile)
	if err != nil {
		log.Fatalf("keyservice: %v", err)
	}
	token := os.Getenv("SOLOYOLO_KEY_SERVICE_TOKEN")
	if *tokenFile != "" {
		b, err := os.ReadFile(*tokenFile)
		if err != nil {
			log.Fatalf("keyservice: %v", err)
		}
		token = strings.TrimSpace(string(b))
	}
	if len(token) < 20 {
		log.Fatal("keyservice: set a token of 20+ characters (SOLOYOLO_KEY_SERVICE_TOKEN or --token-file)")
	}
	nets, err := seal.ParseAllow(*allow)
	if err != nil {
		log.Fatalf("keyservice: %v", err)
	}
	srv := &http.Server{Addr: *listen, ReadHeaderTimeout: 10 * time.Second, ReadTimeout: 30 * time.Second,
		Handler: &seal.Server{Master: master, Token: token, Allow: nets, Log: log.Default(), MaxUnwraps: *maxUnwraps}}
	go func() {
		<-ctx.Done()
		_ = srv.Close()
	}()
	log.Printf("keyservice: on %s (tls %v, %d allowed ranges)", *listen, *cert != "", len(nets))
	if *cert != "" {
		err = srv.ListenAndServeTLS(*cert, *key)
	} else {
		err = srv.ListenAndServe()
	}
	if err != nil && !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}

// showIMessage has nothing to ask: Messages' database is either readable or it isn't, so a permission step ends the
// link rather than asking again forever.
func showIMessage(s adapter.LoginStep) string {
	switch s.Kind {
	case "permission":
		log.Fatalf("link: %s", s.Payload)
	case "done":
		fmt.Println("Reading Messages on this Mac. Syncing history; Ctrl-C to stop.")
	}
	return ""
}

func showWhatsApp(codeFile string) func(adapter.LoginStep) string {
	return func(s adapter.LoginStep) string {
		switch s.Kind {
		case "code":
			fmt.Printf("\nPairing code: %s\n\n", s.Payload)
			_ = os.WriteFile(codeFile, []byte(strings.Fields(s.Payload)[0]+"\n"), 0o600)
		case "qr":
			fmt.Printf("QR (render it, or use --phone instead): %s\n", s.Payload)
		case "done":
			os.Remove(codeFile)
			fmt.Printf("Linked as %s. Syncing history; Ctrl-C to stop.\n", s.Payload)
		}
		return ""
	}
}

// showTelegram prints one line per step and reads the answer from stdin, so a person at a
// terminal and a program holding the pipe drive it the same way.
func showTelegram(in *bufio.Reader) func(adapter.LoginStep) string {
	return func(s adapter.LoginStep) string {
		switch s.Kind {
		case "phone":
			fmt.Printf("Telegram phone needed: %s\n", s.Payload)
		case "code":
			fmt.Printf("Telegram code needed: %s\n", s.Payload)
		case "password":
			fmt.Printf("Telegram password needed: %s\n", s.Payload)
		case "done":
			fmt.Printf("Linked as %s. Syncing history; Ctrl-C to stop.\n", s.Payload)
			return ""
		default:
			return ""
		}
		if s.Kind == "password" {
			defer echo(echo(false)) // keep the password off the screen when typed at a terminal
		}
		line, err := in.ReadString('\n')
		if strings.TrimSpace(line) == "" && err != nil {
			log.Fatalf("link: no answer on stdin: %v", err) // an empty answer would ask again forever
		}
		return strings.TrimRight(line, "\r\n")
	}
}

// echo turns terminal echo on or off when stdin is a terminal and returns the opposite setting.
func echo(on bool) bool {
	if fi, err := os.Stdin.Stat(); err != nil || fi.Mode()&os.ModeCharDevice == 0 {
		return !on
	}
	arg := "-echo"
	if on {
		arg = "echo"
	}
	cmd := exec.Command("stty", arg)
	cmd.Stdin = os.Stdin
	_ = cmd.Run()
	if on {
		fmt.Println()
	}
	return !on
}

// report prints what the store holds (or, as a connector, how many events wait for the hub) every 15 seconds
// while it changes.
func report(ctx context.Context, st *store.Store, rs *relay.Store) {
	if rs != nil {
		reportQueue(ctx, rs)
		return
	}
	var last store.Stats
	t := time.NewTicker(15 * time.Second)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			now, err := st.Stats(ctx)
			if err == nil && now != last {
				log.Printf("store: %d people, %d messages, %d group lines", now.People, now.Messages, now.GroupLines)
				last = now
			}
		}
	}
}

func reportQueue(ctx context.Context, rs *relay.Store) {
	last := -1
	t := time.NewTicker(15 * time.Second)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			if n, err := rs.Queued(ctx); err == nil && n != last {
				log.Printf("relay: %d events waiting for the hub", n)
				last = n
			}
		}
	}
}
