package protocol

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strconv"
	"testing"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
)

const testToken = "test-token-made-up-0123456789"

// newHub makes a users/ folder with one person ("asha") whose token may send whatsapp and imessage.
func newHub(t *testing.T) (*Hub, string) {
	t.Helper()
	root := t.TempDir()
	dir := filepath.Join(root, "asha")
	if err := os.MkdirAll(dir, 0o700); err != nil {
		t.Fatal(err)
	}
	f := map[string]any{"tokens": []map[string]any{{"id": "t1", "name": "Test Mac", "hash": Hash(testToken),
		"networks": []string{"whatsapp", "imessage"}}}}
	raw, _ := json.Marshal(f)
	if err := os.WriteFile(filepath.Join(dir, TokenFile), raw, 0o600); err != nil {
		t.Fatal(err)
	}
	h := NewHub(root)
	t.Cleanup(h.Close)
	return h, root
}

func call(t *testing.T, h http.Handler, path, token string, version int, body any) (*httptest.ResponseRecorder, Error) {
	t.Helper()
	raw, _ := json.Marshal(body)
	r := httptest.NewRequest(http.MethodPost, path, bytes.NewReader(raw))
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set(Header, strconv.Itoa(version))
	if token != "" {
		r.Header.Set("Authorization", "Bearer "+token)
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	var e Error
	if w.Code >= 400 {
		_ = json.Unmarshal(w.Body.Bytes(), &e)
	}
	return w, e
}

func envelope(e adapter.Event) json.RawMessage {
	raw, _ := json.Marshal(Envelope{Account: "whatsapp-1", Event: e})
	return raw
}

func msg(id, text string) adapter.Event {
	return adapter.Event{Kind: adapter.EventMessage, Network: "whatsapp", RemoteID: id, ChatID: "15550000001@s.whatsapp.net",
		Sender: "15550000001@s.whatsapp.net", Time: time.Date(2026, 12, 1, 10, 0, 0, 0, time.UTC), Text: text, Name: "Made Up"}
}

func TestHubRefusals(t *testing.T) {
	h, _ := newHub(t)
	if w, _ := call(t, h, PathHello, "", Version, Hello{Protocol: 1}); w.Code != http.StatusUnauthorized {
		t.Fatalf("no token: %d", w.Code)
	}
	if w, _ := call(t, h, PathHello, "wrong-token-made-up-0123456789", Version, Hello{Protocol: 1}); w.Code != http.StatusUnauthorized {
		t.Fatalf("wrong token: %d", w.Code)
	}
	w, e := call(t, h, PathHello, testToken, 2, Hello{Protocol: 2})
	if w.Code != http.StatusUpgradeRequired || len(e.Supported) != 1 || e.Supported[0] != 1 {
		t.Fatalf("version 2: %d %+v", w.Code, e)
	}
	if w, _ := call(t, h, "/v2/connector/hello", testToken, 2, Hello{Protocol: 2}); w.Code != http.StatusUpgradeRequired {
		t.Fatalf("/v2 path: %d", w.Code)
	}
	r := httptest.NewRequest(http.MethodGet, PathHello, nil)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, r)
	if rec.Code != http.StatusMethodNotAllowed {
		t.Fatalf("GET: %d", rec.Code)
	}
}

func TestHubHelloEventsStatus(t *testing.T) {
	h, root := newHub(t)
	w, _ := call(t, h, PathHello, testToken, Version, Hello{Protocol: 1,
		Connector: Connector{Name: "connectord", Version: "test", Platform: "linux/amd64"},
		Accounts: []Account{{ID: "whatsapp-1", Network: "whatsapp", RemoteUser: "15550000009"},
			{ID: "slack-1", Network: "slack", RemoteUser: "U1"}}})
	if w.Code != 200 {
		t.Fatalf("hello: %d %s", w.Code, w.Body)
	}
	var hr HelloReply
	_ = json.Unmarshal(w.Body.Bytes(), &hr)
	if hr.Person != "asha" || hr.MaxBatch != MaxBatch {
		t.Fatalf("hello reply: %+v", hr)
	}
	st, err := h.store("asha")
	if err != nil {
		t.Fatal(err)
	}
	accts, _ := st.Accounts(t.Context())
	if len(accts) != 1 || accts[0].ID != "t1:whatsapp-1" {
		t.Fatalf("accounts: %+v (slack isn't allowed for this token)", accts)
	}

	slack := msg("s1", "made up")
	slack.Network = "slack"
	read := msg("r1", "")
	read.Kind = adapter.EventRead
	b := Batch{Protocol: 1, Seq: 7, Events: []json.RawMessage{envelope(msg("m1", "Can you send the deck by Friday?")),
		envelope(msg("m1", "Can you send the deck by Friday?")), envelope(slack), envelope(read)}}
	w, _ = call(t, h, PathEvents, testToken, Version, b)
	if w.Code != 200 {
		t.Fatalf("events: %d %s", w.Code, w.Body)
	}
	var ack Ack
	_ = json.Unmarshal(w.Body.Bytes(), &ack)
	if ack.Acked != 7 || ack.Stored != 1 || ack.Duplicates != 1 || ack.Ignored != 2 {
		t.Fatalf("ack: %+v", ack)
	}
	if n, _ := st.MessageCount(t.Context()); n != 1 {
		t.Fatalf("messages stored: %d", n)
	}

	// A bad event anywhere refuses the whole batch and says which one.
	bad := msg("", "no id")
	w, e := call(t, h, PathEvents, testToken, Version, Batch{Protocol: 1, Seq: 8,
		Events: []json.RawMessage{envelope(msg("m2", "fine")), envelope(bad)}})
	if w.Code != http.StatusUnprocessableEntity || e.Index == nil || *e.Index != 1 {
		t.Fatalf("bad event: %d %+v", w.Code, e)
	}
	if n, _ := st.MessageCount(t.Context()); n != 1 {
		t.Fatalf("a refused batch stored something: %d", n)
	}

	w, _ = call(t, h, PathStatus, testToken, Version, Status{Protocol: 1, Account: "whatsapp-1", State: "connected"})
	if w.Code != 200 {
		t.Fatalf("status: %d %s", w.Code, w.Body)
	}
	if w, _ := call(t, h, PathStatus, testToken, Version, Status{Protocol: 1, Account: "whatsapp-1", State: "dancing"}); w.Code != 400 {
		t.Fatalf("unknown state: %d", w.Code)
	}
	raw, err := os.ReadFile(filepath.Join(root, "asha", StatusFile))
	if err != nil {
		t.Fatal(err)
	}
	var f statusFile
	_ = json.Unmarshal(raw, &f)
	if f.Accounts["t1:whatsapp-1"].State != "connected" || f.Connectors["t1"].Name != "Test Mac" {
		t.Fatalf("status file: %s", raw)
	}
	if bytes.Contains(raw, []byte("deck")) {
		t.Fatal("status file holds message text")
	}
}

func TestTokensRevoked(t *testing.T) {
	h, root := newHub(t)
	h.Tokens.Refresh = time.Nanosecond
	if _, ok := h.Tokens.Lookup(testToken); !ok {
		t.Fatal("token not found")
	}
	if err := os.WriteFile(filepath.Join(root, "asha", TokenFile), []byte(`{"tokens":[]}`), 0o600); err != nil {
		t.Fatal(err)
	}
	time.Sleep(time.Millisecond)
	if _, ok := h.Tokens.Lookup(testToken); ok {
		t.Fatal("a removed token still works")
	}
}
