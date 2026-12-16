package relay

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
	"github.com/yasharma117/soloyolo/connectord/internal/protocol"
	"github.com/yasharma117/soloyolo/connectord/internal/store"
)

const token = "relay-test-token-made-up-0123456789"

func msg(id string) adapter.Event {
	return adapter.Event{Kind: adapter.EventMessage, Network: "whatsapp", RemoteID: id, ChatID: "15550000001@s.whatsapp.net",
		Sender: "15550000001@s.whatsapp.net", Time: time.Date(2026, 12, 1, 10, 0, 0, 0, time.UTC), Text: "made up " + id}
}

func open(t *testing.T) *Store {
	t.Helper()
	s, err := Open(filepath.Join(t.TempDir(), "relay.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return s
}

func TestStoreQueue(t *testing.T) {
	ctx := t.Context()
	s := open(t)
	for _, id := range []string{"a", "b", "a", "c"} {
		if _, err := s.Enqueue(ctx, "whatsapp-1", msg(id)); err != nil {
			t.Fatal(err)
		}
	}
	if n, _ := s.Queued(ctx); n != 3 {
		t.Fatalf("queued %d, want 3 (the second a is a duplicate)", n)
	}
	items, err := s.Pending(ctx, 2, 1<<20)
	if err != nil || len(items) != 2 {
		t.Fatalf("pending: %v %d", err, len(items))
	}
	var env protocol.Envelope
	if err := json.Unmarshal(items[0].Body, &env); err != nil || env.Account != "whatsapp-1" || env.Event.RemoteID != "a" {
		t.Fatalf("envelope: %v %+v", err, env)
	}
	if one, _ := s.Pending(ctx, 10, 1); len(one) != 1 {
		t.Fatalf("a byte limit still returns one item, got %d", len(one))
	}
	if err := s.Ack(ctx, items[1].Seq); err != nil {
		t.Fatal(err)
	}
	if n, _ := s.Queued(ctx); n != 1 {
		t.Fatalf("after ack: %d", n)
	}
	// Sent and acked ids stay seen: history sync doesn't send them again.
	if isNew, _ := s.Enqueue(ctx, "", msg("a")); isNew {
		t.Fatal("an acked id was queued again")
	}
}

func TestCheckURL(t *testing.T) {
	for raw, ok := range map[string]bool{"https://soloyolo.example.com": true, "http://localhost:8766": true,
		"http://127.0.0.1:8766": true, "http://hub:8766": true, "http://soloyolo.example.com": false,
		"http://10.0.0.5:8766": false, "ftp://hub": false, "https://hub/path": false} {
		if _, err := CheckURL(raw); (err == nil) != ok {
			t.Errorf("%s: %v", raw, err)
		}
	}
}

// TestRelayToHub runs a connector's queue against a real hub on made-up events.
func TestRelayToHub(t *testing.T) {
	root := t.TempDir()
	if err := os.MkdirAll(filepath.Join(root, "asha"), 0o700); err != nil {
		t.Fatal(err)
	}
	f, _ := json.Marshal(map[string]any{"tokens": []map[string]any{{"id": "mac", "name": "Made-up Mac",
		"hash": protocol.Hash(token), "networks": []string{"whatsapp"}}}})
	if err := os.WriteFile(filepath.Join(root, "asha", protocol.TokenFile), f, 0o600); err != nil {
		t.Fatal(err)
	}
	hub := protocol.NewHub(root)
	defer hub.Close()
	srv := httptest.NewServer(hub)
	defer srv.Close()

	ctx, cancel := context.WithTimeout(t.Context(), 20*time.Second)
	defer cancel()
	s := open(t)
	if err := s.PutAccount(ctx, store.Account{ID: "whatsapp-1", Network: "whatsapp", RemoteUser: "15550000009"}); err != nil {
		t.Fatal(err)
	}
	c, err := NewClient(srv.URL, token, "test", s)
	if err != nil {
		t.Fatal(err)
	}
	c.maxBatch = 2 // several rounds
	for _, id := range []string{"1", "2", "3", "4", "5"} {
		s.Enqueue(ctx, "whatsapp-1", msg(id))
	}
	bad := msg("6")
	bad.Time = time.Time{} // the hub refuses this one; it must not block the rest
	s.Enqueue(ctx, "whatsapp-1", bad)
	s.Enqueue(ctx, "whatsapp-1", msg("7"))
	c.Status(map[string]any{"account": "whatsapp-1", "state": "connected"})
	go c.Run(ctx)

	for {
		if n, _ := s.Queued(ctx); n == 0 {
			break
		}
		select {
		case <-ctx.Done():
			n, _ := s.Queued(context.Background())
			t.Fatalf("outbox never emptied: %d left", n)
		case <-time.After(20 * time.Millisecond):
		}
	}
	st, err := store.Open(filepath.Join(root, "asha", "soloyolo.db"))
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()
	if n, _ := st.MessageCount(ctx); n != 6 {
		t.Fatalf("hub stored %d messages, want 6", n)
	}
	accts, _ := st.Accounts(ctx)
	if len(accts) != 1 || accts[0].ID != "mac:whatsapp-1" {
		t.Fatalf("hub accounts: %+v", accts)
	}
	raw, _ := os.ReadFile(filepath.Join(root, "asha", protocol.StatusFile))
	var status struct {
		Accounts map[string]struct{ State string } `json:"accounts"`
	}
	_ = json.Unmarshal(raw, &status)
	if status.Accounts["mac:whatsapp-1"].State != "connected" {
		t.Fatalf("status: %s", raw)
	}
}
