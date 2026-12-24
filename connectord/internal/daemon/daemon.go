// Package daemon exposes the adapters over JSON-RPC 2.0 on stdio, one JSON object per line.
// This is the same shape Mesh uses between Electron and mesh-integrations (REPORT.md 2.5):
// the UI spawns connectord as a child process and owns its lifetime.
//
// Requests:  networks.list, accounts.list, accounts.add, accounts.login, accounts.connect,
//
//	messages.send, contacts.list
//
// Notifications from the daemon: "event" (a new live message) and "account.status".
package daemon

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"os"
	"path/filepath"
	"slices"
	"sync"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
	"github.com/yasharma117/soloyolo/connectord/internal/store"
)

// Store is where the daemon keeps accounts and events. *store.Store is the local-first one (the whole message
// history on this machine); relay.Store keeps only what a connector needs to forward events to a hub
// (docs/PROTOCOL.md).
type Store interface {
	Accounts(ctx context.Context) ([]store.Account, error)
	PutAccount(ctx context.Context, a store.Account) error
	AddEvent(ctx context.Context, e adapter.Event) (bool, error)
}

type Daemon struct {
	reg     *adapter.Registry
	store   Store
	dataDir string

	// OnStatus, when set, also gets every account.status notification (a relay forwards them to the hub).
	OnStatus func(status map[string]any)
	// OnAccounts, when set, is called after an account is linked (a relay says hello again).
	OnAccounts func()

	mu       sync.Mutex
	adapters map[string]adapter.Adapter
	pumping  map[string]bool

	outMu sync.Mutex
	out   *json.Encoder
}

func New(reg *adapter.Registry, st Store, dataDir string) *Daemon {
	return &Daemon{reg: reg, store: st, dataDir: dataDir,
		adapters: map[string]adapter.Adapter{}, pumping: map[string]bool{}}
}

type request struct {
	JSONRPC string          `json:"jsonrpc"`
	ID      json.RawMessage `json:"id,omitempty"`
	Method  string          `json:"method"`
	Params  json.RawMessage `json:"params,omitempty"`
}

type rpcError struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

type response struct {
	JSONRPC string          `json:"jsonrpc"`
	ID      json.RawMessage `json:"id"`
	Result  any             `json:"result,omitempty"`
	Error   *rpcError       `json:"error,omitempty"`
}

type notification struct {
	JSONRPC string `json:"jsonrpc"`
	Method  string `json:"method"`
	Params  any    `json:"params"`
}

func (d *Daemon) write(v any) {
	d.outMu.Lock()
	defer d.outMu.Unlock()
	if err := d.out.Encode(v); err != nil {
		log.Printf("write: %v", err)
	}
}

func (d *Daemon) notify(method string, params any) {
	d.write(notification{JSONRPC: "2.0", Method: method, Params: params})
	if method == "account.status" && d.OnStatus != nil {
		status := map[string]any{}
		switch p := params.(type) {
		case map[string]string:
			for k, v := range p {
				status[k] = v
			}
		case map[string]any:
			for k, v := range p {
				status[k] = v
			}
		}
		d.OnStatus(status)
	}
}

func (d *Daemon) accountsChanged() {
	if d.OnAccounts != nil {
		d.OnAccounts()
	}
}

// Serve reads requests from r until EOF. Requests run in order, except accounts.login,
// which runs concurrently because a step can block waiting for a QR scan.
func (d *Daemon) Serve(ctx context.Context, r io.Reader, w io.Writer) error {
	d.out = json.NewEncoder(w)
	d.resume(ctx)
	// Read stdin on its own goroutine so a cancelled ctx (SIGINT/SIGTERM) ends Serve even while
	// stdin stays open; the scanner would otherwise block until EOF and skip closeAll.
	lines := make(chan []byte)
	scanErr := make(chan error, 1)
	go func() {
		defer close(lines)
		sc := bufio.NewScanner(r)
		sc.Buffer(make([]byte, 1<<20), 16<<20)
		for sc.Scan() {
			select {
			case lines <- append([]byte(nil), sc.Bytes()...):
			case <-ctx.Done():
				return
			}
		}
		scanErr <- sc.Err()
	}()
	var wg sync.WaitGroup
loop:
	for {
		var line []byte
		select {
		case <-ctx.Done():
			break loop
		case b, ok := <-lines:
			if !ok {
				break loop
			}
			line = b
		}
		var req request
		if err := json.Unmarshal(line, &req); err != nil {
			d.write(response{JSONRPC: "2.0", ID: json.RawMessage("null"), Error: &rpcError{-32700, "parse error"}})
			continue
		}
		handle := func() {
			result, err := d.call(ctx, req.Method, req.Params)
			if req.ID == nil {
				return // a notification from the client: no reply
			}
			resp := response{JSONRPC: "2.0", ID: req.ID, Result: result}
			if err != nil {
				code := -32000
				if errors.Is(err, errUnknownMethod) {
					code = -32601
				}
				resp.Result, resp.Error = nil, &rpcError{code, err.Error()}
			} else if result == nil {
				resp.Result = struct{}{}
			}
			d.write(resp)
		}
		if req.Method == "accounts.login" {
			// A login step can block on a QR scan; don't hold up other requests.
			wg.Add(1)
			go func() { defer wg.Done(); handle() }()
		} else {
			handle() // in order, so a pipelined add-then-login sees the account
		}
	}
	wg.Wait()
	d.closeAll()
	select {
	case err := <-scanErr:
		return err
	default:
		return nil // cancelled
	}
}

var errUnknownMethod = errors.New("method not found")

func (d *Daemon) call(ctx context.Context, method string, raw json.RawMessage) (any, error) {
	var p struct {
		Network string `json:"network"`
		Account string `json:"account"`
		Value   string `json:"value"`
		ChatID  string `json:"chat_id"`
		Text    string `json:"text"`
	}
	if len(raw) > 0 {
		if err := json.Unmarshal(raw, &p); err != nil {
			return nil, fmt.Errorf("params: %w", err)
		}
	}
	switch method {
	case "networks.list":
		return d.reg.Networks(), nil
	case "accounts.list":
		return d.store.Accounts(ctx)
	case "accounts.add":
		return d.addAccount(ctx, p.Network)
	case "accounts.login":
		a, err := d.adapterFor(p.Account)
		if err != nil {
			return nil, err
		}
		step, err := a.Login(ctx, adapter.LoginInput{Value: p.Value})
		if err == nil && step.Kind == "done" {
			if err := d.store.PutAccount(ctx, store.Account{ID: p.Account, Network: a.Network(), RemoteUser: step.Payload}); err != nil {
				return nil, err
			}
			d.accountsChanged()
			err = d.connect(ctx, p.Account, a)
		}
		return step, err
	case "accounts.connect":
		a, err := d.adapterFor(p.Account)
		if err != nil {
			return nil, err
		}
		return nil, d.connect(ctx, p.Account, a)
	case "messages.send":
		a, err := d.adapterFor(p.Account)
		if err != nil {
			return nil, err
		}
		id, err := a.Send(ctx, p.ChatID, adapter.Outgoing{Text: p.Text})
		return map[string]string{"remote_id": id}, err
	case "accounts.logout":
		return nil, d.Logout(ctx, p.Network, p.Account)
	case "contacts.list":
		a, err := d.adapterFor(p.Account)
		if err != nil {
			return nil, err
		}
		return a.Contacts(ctx)
	}
	return nil, fmt.Errorf("%w: %s", errUnknownMethod, method)
}

func (d *Daemon) addAccount(ctx context.Context, network string) (store.Account, error) {
	existing, err := d.store.Accounts(ctx)
	if err != nil {
		return store.Account{}, err
	}
	n := 1
	for _, a := range existing {
		if a.Network == network {
			n++
		}
	}
	acct := store.Account{ID: fmt.Sprintf("%s-%d", network, n), Network: network}
	// Check the name only: building an adapter here would start (and leak) its goroutines.
	if !slices.Contains(d.reg.Networks(), network) {
		return store.Account{}, fmt.Errorf("unknown network %q", network)
	}
	return acct, d.store.PutAccount(ctx, acct)
}

// Logout unlinks every account of network (or just the one named), wipes its keys and folder, and forgets it.
// It returns adapter.ErrWipedNotUnlinked (wrapped) when the keys are gone but the network couldn't be told.
func (d *Daemon) Logout(ctx context.Context, network, account string) error {
	accts, err := d.store.Accounts(ctx)
	if err != nil {
		return err
	}
	var errs []error
	found := false
	for _, acct := range accts {
		if (account != "" && acct.ID != account) || (account == "" && acct.Network != network) {
			continue
		}
		found = true
		a, err := d.adapterFor(acct.ID)
		if err != nil {
			errs = append(errs, err)
			continue
		}
		lo, ok := a.(adapter.LogoutAdapter)
		if !ok {
			errs = append(errs, fmt.Errorf("%s: %w", acct.Network, adapter.ErrUnsupported))
			continue
		}
		if err := lo.Logout(ctx); err != nil {
			if !errors.Is(err, adapter.ErrWipedNotUnlinked) {
				errs = append(errs, err)
				continue
			}
			errs = append(errs, err) // wiped: go on and forget the account
		}
		a.Close()
		d.mu.Lock()
		delete(d.adapters, acct.ID)
		delete(d.pumping, acct.ID)
		d.mu.Unlock()
		if err := os.RemoveAll(d.accountDir(acct.ID)); err != nil {
			errs = append(errs, err)
		}
		if del, ok := d.store.(interface {
			DeleteAccount(context.Context, string) error
		}); ok {
			if err := del.DeleteAccount(ctx, acct.ID); err != nil {
				errs = append(errs, err)
			}
		}
	}
	if !found {
		return fmt.Errorf("no linked %s account", network+account)
	}
	d.accountsChanged()
	return errors.Join(errs...)
}

func (d *Daemon) accountDir(id string) string { return filepath.Join(d.dataDir, "accounts", id) }

func (d *Daemon) adapterFor(accountID string) (adapter.Adapter, error) {
	d.mu.Lock()
	defer d.mu.Unlock()
	if a, ok := d.adapters[accountID]; ok {
		return a, nil
	}
	accts, err := d.store.Accounts(context.Background())
	if err != nil {
		return nil, err
	}
	for _, acct := range accts {
		if acct.ID == accountID {
			a, err := d.reg.New(acct.Network, acct.ID, d.accountDir(acct.ID))
			if err != nil {
				return nil, err
			}
			d.adapters[accountID] = a
			return a, nil
		}
	}
	return nil, fmt.Errorf("unknown account %q", accountID)
}

// connect starts the adapter and, once per account, a pump from its events into the store.
func (d *Daemon) connect(ctx context.Context, id string, a adapter.Adapter) error {
	d.mu.Lock()
	start := !d.pumping[id]
	d.pumping[id] = true
	d.mu.Unlock()
	if start {
		go d.pump(id, a)
	}
	err := a.Connect(context.WithoutCancel(ctx)) // outlive the request that asked for it
	status := map[string]string{"account": id, "state": "connected"}
	if err != nil {
		status["state"], status["error"] = "error", err.Error()
	}
	d.notify("account.status", status)
	return err
}

func (d *Daemon) pump(id string, a adapter.Adapter) {
	ctx := context.Background()
	history := 0
	for ev := range a.Events() {
		if ev.Kind == adapter.EventLogout {
			d.notify("account.status", map[string]string{"account": id, "state": "logged_out"})
			continue
		}
		isNew, err := d.addEvent(ctx, id, ev)
		if err != nil {
			log.Printf("%s: store: %v", id, err)
			continue
		}
		if !isNew {
			continue
		}
		if ev.History {
			if history++; history%500 == 0 {
				d.notify("account.status", map[string]any{"account": id, "state": "syncing", "history": history})
			}
			continue
		}
		d.notify("event", map[string]any{"account": id, "event": ev})
	}
}

// addEvent stores an event, telling a store that wants it which account saw it (a relay forwards that).
func (d *Daemon) addEvent(ctx context.Context, account string, ev adapter.Event) (bool, error) {
	if q, ok := d.store.(interface {
		Enqueue(context.Context, string, adapter.Event) (bool, error)
	}); ok {
		return q.Enqueue(ctx, account, ev)
	}
	return d.store.AddEvent(ctx, ev)
}

// resume reconnects accounts that are already linked, so a restart needs no user action.
func (d *Daemon) resume(ctx context.Context) {
	accts, err := d.store.Accounts(ctx)
	if err != nil {
		log.Printf("resume: %v", err)
		return
	}
	for _, acct := range accts {
		if acct.RemoteUser == "" {
			continue
		}
		if a, err := d.adapterFor(acct.ID); err == nil {
			go func() { _ = d.connect(ctx, acct.ID, a) }()
		}
	}
}

// --- command-line mode: the same accounts and pump, without a UI on the other end ----------

// Link links a new account for network and keeps it syncing. phone, if set, asks for a pairing
// code instead of a QR code on WhatsApp (the only way that works when the screen showing it is
// elsewhere), and is the number Telegram sends its login code to. show gets each step to
// display and returns the user's answer to it: the code or password Telegram asks for, or ""
// for a step that only waits (a QR code, a WhatsApp pairing code). An account that is already
// linked is returned as is.
func (d *Daemon) Link(ctx context.Context, w io.Writer, network, phone string, show func(adapter.LoginStep) string) (store.Account, error) {
	d.out = json.NewEncoder(w)
	accts, err := d.store.Accounts(ctx)
	if err != nil {
		return store.Account{}, err
	}
	var acct store.Account
	for _, a := range accts {
		if a.Network != network {
			continue
		}
		if a.RemoteUser != "" {
			return a, d.connectAccount(ctx, a.ID)
		}
		acct = a // a link that never finished: reuse it
	}
	if acct.ID == "" {
		if acct, err = d.addAccount(ctx, network); err != nil {
			return store.Account{}, err
		}
	}
	a, err := d.adapterFor(acct.ID)
	if err != nil {
		return store.Account{}, err
	}
	step, err := a.Login(ctx, adapter.LoginInput{Value: phone})
	for err == nil && step.Kind != "done" {
		step, err = a.Login(ctx, adapter.LoginInput{Value: show(step)})
	}
	if err != nil {
		return store.Account{}, err
	}
	acct.RemoteUser = step.Payload
	if err := d.store.PutAccount(ctx, acct); err != nil {
		return store.Account{}, err
	}
	d.accountsChanged()
	show(step)
	return acct, d.connect(ctx, acct.ID, a)
}

func (d *Daemon) connectAccount(ctx context.Context, id string) error {
	a, err := d.adapterFor(id)
	if err != nil {
		return err
	}
	return d.connect(ctx, id, a)
}

// Sync reconnects every linked account and writes their events into the store until ctx ends.
func (d *Daemon) Sync(ctx context.Context, w io.Writer) {
	if d.out == nil {
		d.out = json.NewEncoder(w)
	}
	d.resume(ctx)
	<-ctx.Done()
	d.closeAll()
}

func (d *Daemon) closeAll() {
	d.mu.Lock()
	defer d.mu.Unlock()
	for id, a := range d.adapters {
		if err := a.Close(); err != nil {
			log.Printf("%s: close: %v", id, err)
		}
	}
}
