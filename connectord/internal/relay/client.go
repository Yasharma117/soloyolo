package relay

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/protocol"
)

// Client sends the outbox to a hub over SCP/1 (docs/PROTOCOL.md section 4 has what each answer means).
type Client struct {
	base    string
	token   string
	store   *Store
	version string
	http    *http.Client

	mu       sync.Mutex
	hello    bool                       // a hello is owed: at start, and after an account is linked
	statuses map[string]protocol.Status // latest per account, sent once
	maxBatch int
	maxBytes int
	poke     chan struct{}
}

// CheckURL refuses a hub address that would send messages in the clear across a network: plain http is only
// for the same machine (a loopback address) or a single-label name on a private container network ("hub").
func CheckURL(raw string) (string, error) {
	u, err := url.Parse(strings.TrimRight(raw, "/"))
	if err != nil || u.Host == "" || (u.Path != "" && u.Path != "/") || u.RawQuery != "" {
		return "", fmt.Errorf("hub address %q: want https://host[:port]", raw)
	}
	switch u.Scheme {
	case "https":
	case "http":
		host := u.Hostname()
		ip := net.ParseIP(host)
		if !(host == "localhost" || (ip != nil && ip.IsLoopback()) || (ip == nil && !strings.Contains(host, "."))) {
			return "", fmt.Errorf("hub address %q: use https (plain http only to this machine or a container name)", raw)
		}
	default:
		return "", fmt.Errorf("hub address %q: want https://", raw)
	}
	return u.Scheme + "://" + u.Host, nil
}

func NewClient(hub, token, version string, st *Store) (*Client, error) {
	base, err := CheckURL(hub)
	if err != nil {
		return nil, err
	}
	if len(strings.TrimSpace(token)) < 20 {
		return nil, errors.New("no connector token: make one with `python -m spike cloud connector-token <person>` " +
			"and put it in SOLOYOLO_CONNECTOR_TOKEN or <data>/connector-token")
	}
	return &Client{base: base, token: strings.TrimSpace(token), store: st, version: version,
		http:  &http.Client{Timeout: 60 * time.Second},
		hello: true, statuses: map[string]protocol.Status{}, maxBatch: protocol.MaxBatch, maxBytes: protocol.MaxBytes / 2,
		poke: make(chan struct{}, 1)}, nil
}

// Hello asks for a hello on the next round (an account was linked).
func (c *Client) Hello() {
	c.mu.Lock()
	c.hello = true
	c.mu.Unlock()
	c.wake()
}

// Status queues an account's latest state for the hub (the daemon's account.status notifications).
func (c *Client) Status(s map[string]any) {
	acct, _ := s["account"].(string)
	state, _ := s["state"].(string)
	if acct == "" || !protocol.States[state] {
		return
	}
	st := protocol.Status{Protocol: protocol.Version, Account: acct, State: state, Time: time.Now().UTC()}
	st.Error, _ = s["error"].(string)
	if n, ok := s["history"].(int); ok {
		st.History = n
	}
	c.mu.Lock()
	c.statuses[acct] = st
	c.mu.Unlock()
	c.wake()
}

func (c *Client) wake() {
	select {
	case c.poke <- struct{}{}:
	default:
	}
}

// httpError is a non-2xx answer from the hub.
type httpError struct {
	code  int
	body  protocol.Error
	retry time.Duration
}

func (e *httpError) Error() string {
	return fmt.Sprintf("hub answered %d: %s", e.code, e.body.Error)
}

func (c *Client) post(ctx context.Context, path string, in, out any) error {
	body, err := json.Marshal(in)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.base+path, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Authorization", "Bearer "+c.token)
	req.Header.Set(protocol.Header, strconv.Itoa(protocol.Version))
	resp, err := c.http.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	raw, _ := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if resp.StatusCode/100 != 2 {
		he := &httpError{code: resp.StatusCode}
		_ = json.Unmarshal(raw, &he.body)
		if s, err := strconv.Atoi(resp.Header.Get("Retry-After")); err == nil {
			he.retry = time.Duration(s) * time.Second
		}
		return he
	}
	if out != nil {
		return json.Unmarshal(raw, out)
	}
	return nil
}

// round does one hello (if owed), the queued statuses, and one batch. It reports whether more is waiting.
func (c *Client) round(ctx context.Context) (more bool, err error) {
	c.mu.Lock()
	sayHello := c.hello
	c.mu.Unlock()
	if sayHello {
		accts, err := c.store.Accounts(ctx)
		if err != nil {
			return false, err
		}
		h := protocol.Hello{Protocol: protocol.Version,
			Connector: protocol.Connector{Name: "connectord", Version: c.version, Platform: runtime.GOOS + "/" + runtime.GOARCH}}
		for _, a := range accts {
			if a.RemoteUser != "" {
				h.Accounts = append(h.Accounts, protocol.Account{ID: a.ID, Network: a.Network, RemoteUser: a.RemoteUser})
			}
		}
		var rep protocol.HelloReply
		if err := c.post(ctx, protocol.PathHello, h, &rep); err != nil {
			return false, err
		}
		c.mu.Lock()
		c.hello = false
		if rep.MaxBatch > 0 && rep.MaxBatch < c.maxBatch {
			c.maxBatch = rep.MaxBatch
		}
		if rep.MaxBytes > 0 && rep.MaxBytes/2 < c.maxBytes {
			c.maxBytes = rep.MaxBytes / 2 // room for the batch's own JSON around the events
		}
		c.mu.Unlock()
		log.Printf("relay: hub knows this connector (protocol %d)", rep.Protocol)
	}

	c.mu.Lock()
	pending := make([]protocol.Status, 0, len(c.statuses))
	for _, s := range c.statuses {
		pending = append(pending, s)
	}
	c.mu.Unlock()
	for _, s := range pending {
		if err := c.post(ctx, protocol.PathStatus, s, nil); err != nil {
			return false, err
		}
		c.mu.Lock()
		if c.statuses[s.Account].Time.Equal(s.Time) {
			delete(c.statuses, s.Account)
		}
		c.mu.Unlock()
	}

	c.mu.Lock()
	maxBatch, maxBytes := c.maxBatch, c.maxBytes
	c.mu.Unlock()
	items, err := c.store.Pending(ctx, maxBatch, maxBytes)
	if err != nil || len(items) == 0 {
		return false, err
	}
	b := protocol.Batch{Protocol: protocol.Version, Seq: items[len(items)-1].Seq}
	for _, it := range items {
		b.Events = append(b.Events, it.Body)
	}
	var ack protocol.Ack
	if err := c.post(ctx, protocol.PathEvents, b, &ack); err != nil {
		var he *httpError
		if errors.As(err, &he) {
			switch {
			case he.code == http.StatusUnprocessableEntity && he.body.Index != nil && *he.body.Index < len(items):
				bad := items[*he.body.Index]
				log.Printf("relay: hub refused one event (%s); dropping it", he.body.Error)
				return true, c.store.Drop(ctx, bad.Seq)
			case he.code == http.StatusRequestEntityTooLarge && len(items) > 1:
				c.mu.Lock()
				c.maxBatch = max(1, len(items)/2)
				c.mu.Unlock()
				return true, nil
			}
		}
		return false, err
	}
	if ack.Acked != b.Seq {
		return false, fmt.Errorf("hub acked batch %d, sent %d", ack.Acked, b.Seq)
	}
	if err := c.store.Ack(ctx, b.Seq); err != nil {
		return false, err
	}
	log.Printf("relay: sent %d events: %d stored, %d duplicates, %d ignored", len(items), ack.Stored, ack.Duplicates, ack.Ignored)
	return len(items) == maxBatch, nil
}

// Run sends until ctx ends, backing off as docs/PROTOCOL.md section 4 says.
func (c *Client) Run(ctx context.Context) {
	backoff := time.Duration(0)
	lastLogged := ""
	for {
		more, err := c.round(ctx)
		wait := 30 * time.Second
		switch {
		case ctx.Err() != nil:
			return
		case err == nil:
			backoff, lastLogged = 0, ""
			if more {
				continue
			}
		default:
			var he *httpError
			msg := err.Error()
			switch {
			case errors.As(err, &he) && (he.code == http.StatusUnauthorized || he.code == http.StatusForbidden):
				wait = 10 * time.Minute
				msg = "the hub doesn't accept this connector token: make a new one with `python -m spike cloud connector-token`"
			case errors.As(err, &he) && he.code == http.StatusUpgradeRequired:
				wait = time.Hour
				msg = fmt.Sprintf("the hub speaks protocol %v and this connectord speaks %d: update one of them", he.body.Supported, protocol.Version)
			case errors.As(err, &he) && he.code == http.StatusTooManyRequests && he.retry > 0:
				wait = he.retry
			default:
				backoff = min(max(2*time.Second, backoff*2), time.Minute)
				wait = backoff
			}
			if msg != lastLogged { // once per kind of failure, not every retry
				log.Printf("relay: %s; retrying in %s", msg, wait.Round(time.Second))
				lastLogged = msg
			}
		}
		t := time.NewTimer(wait)
		if err != nil { // a failing hub: keep to the wait, don't retry on every new event
			select {
			case <-ctx.Done():
				t.Stop()
				return
			case <-t.C:
			}
			continue
		}
		select {
		case <-ctx.Done():
			t.Stop()
			return
		case <-c.store.Wake:
		case <-c.poke:
		case <-t.C:
		}
		t.Stop()
	}
}
