package protocol

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
	"github.com/yasharma117/soloyolo/connectord/internal/store"
)

// StatusFile is where the hub writes how each of a person's accounts and connectors is doing.
const StatusFile = "connector-status.json"

// Hub receives SCP/1 from connectors and writes each person's events into users/<person>/soloyolo.db.
// It is the only writer of those stores from the networks; the API server and the reader write marks and
// items into the same files, which SQLite's WAL and busy timeout allow.
type Hub struct {
	Root   string // the users/ folder: one folder per person
	Tokens *Tokens

	mu     sync.Mutex
	stores map[string]*store.Store
	files  sync.Mutex // status files
}

func NewHub(root string) *Hub {
	return &Hub{Root: root, Tokens: &Tokens{Root: root}, stores: map[string]*store.Store{}}
}

func (h *Hub) Close() {
	h.mu.Lock()
	defer h.mu.Unlock()
	for _, s := range h.stores {
		s.Close()
	}
	h.stores = map[string]*store.Store{}
}

func (h *Hub) store(person string) (*store.Store, error) {
	h.mu.Lock()
	defer h.mu.Unlock()
	if s, ok := h.stores[person]; ok {
		return s, nil
	}
	dir := filepath.Join(h.Root, person)
	if fi, err := os.Stat(dir); err != nil || !fi.IsDir() {
		return nil, fmt.Errorf("no folder for %s", person)
	}
	s, err := store.Open(filepath.Join(dir, "soloyolo.db"))
	if err != nil {
		return nil, err
	}
	h.stores[person] = s
	return s, nil
}

func fail(w http.ResponseWriter, code int, e Error) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(e)
}

func reply(w http.ResponseWriter, v any) {
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}

func (h *Hub) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	if r.URL.Path == "/healthz" && r.Method == http.MethodGet {
		_, _ = w.Write([]byte("ok\n"))
		return
	}
	if !strings.HasPrefix(r.URL.Path, "/v1/connector/") {
		if strings.HasPrefix(r.URL.Path, "/v") && strings.Contains(r.URL.Path, "/connector/") {
			fail(w, http.StatusUpgradeRequired, Error{Error: "this hub speaks protocol 1", Supported: []int{Version}})
			return
		}
		fail(w, http.StatusNotFound, Error{Error: "not found"})
		return
	}
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", "POST")
		fail(w, http.StatusMethodNotAllowed, Error{Error: "POST only"})
		return
	}
	if v := r.Header.Get(Header); v != strconv.Itoa(Version) {
		fail(w, http.StatusUpgradeRequired, Error{Error: fmt.Sprintf("this hub speaks protocol %d; the request said %q", Version, v),
			Supported: []int{Version}})
		return
	}
	grant, ok := h.Tokens.Lookup(strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer "))
	if !ok {
		fail(w, http.StatusUnauthorized, Error{Error: "unknown connector token"})
		return
	}
	if ct := strings.TrimSpace(strings.SplitN(r.Header.Get("Content-Type"), ";", 2)[0]); ct != "application/json" {
		fail(w, http.StatusUnsupportedMediaType, Error{Error: "application/json only"})
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, MaxBytes)
	switch r.URL.Path {
	case PathHello:
		h.hello(w, r, grant)
	case PathEvents:
		h.events(w, r, grant)
	case PathStatus:
		h.status(w, r, grant)
	default:
		fail(w, http.StatusNotFound, Error{Error: "not found"})
	}
}

func decode(w http.ResponseWriter, r *http.Request, v any) bool {
	if err := json.NewDecoder(r.Body).Decode(v); err != nil {
		var tooBig *http.MaxBytesError
		if errors.As(err, &tooBig) {
			fail(w, http.StatusRequestEntityTooLarge, Error{Error: fmt.Sprintf("body over %d bytes", MaxBytes)})
		} else {
			fail(w, http.StatusBadRequest, Error{Error: "malformed JSON"})
		}
		return false
	}
	return true
}

func (h *Hub) hello(w http.ResponseWriter, r *http.Request, g Grant) {
	var m Hello
	if !decode(w, r, &m) {
		return
	}
	if m.Protocol != Version {
		fail(w, http.StatusBadRequest, Error{Error: "protocol must be 1"})
		return
	}
	st, err := h.store(g.Person)
	if err != nil {
		fail(w, http.StatusForbidden, Error{Error: "no store for this token"})
		return
	}
	for _, a := range m.Accounts {
		if a.ID == "" || a.Network == "" || !g.Allows(a.Network) {
			continue
		}
		// The connector's own account ids can clash between two connectors (a Mac's whatsapp-1 and the
		// cloud's whatsapp-1); the token id keeps them apart.
		if err := st.PutAccount(r.Context(), store.Account{ID: g.TokenID + ":" + a.ID, Network: a.Network, RemoteUser: a.RemoteUser}); err != nil {
			log.Printf("hub: %s: account: %v", g.Person, err)
			fail(w, http.StatusInternalServerError, Error{Error: "could not save the account"})
			return
		}
	}
	h.writeStatus(g.Person, func(s *statusFile) {
		s.Connectors[g.TokenID] = connectorStatus{Name: g.Name, Software: clip(m.Connector.Name+" "+m.Connector.Version, 60),
			Platform: clip(m.Connector.Platform, 40), Accounts: len(m.Accounts), Seen: time.Now().UTC()}
	})
	log.Printf("hub: %s: hello from %s (%d accounts)", g.Person, g.TokenID, len(m.Accounts))
	reply(w, HelloReply{Protocol: Version, Person: g.Person, MaxBatch: MaxBatch, MaxBytes: MaxBytes})
}

// stored is what the store keeps today; other valid kinds are acked as ignored.
var stored = map[adapter.EventKind]bool{adapter.EventMessage: true, adapter.EventCall: true, adapter.EventContact: true}

func validate(e adapter.Event) error {
	switch {
	case !Kinds[e.Kind]:
		return fmt.Errorf("unknown kind %q", e.Kind)
	case e.Network == "":
		return errors.New("network is empty")
	case (e.Kind == adapter.EventMessage || e.Kind == adapter.EventCall) && e.RemoteID == "":
		return errors.New("remote_id is empty")
	case (e.Kind == adapter.EventMessage || e.Kind == adapter.EventCall) && e.Time.IsZero():
		return errors.New("time is missing")
	}
	return nil
}

func (h *Hub) events(w http.ResponseWriter, r *http.Request, g Grant) {
	var b Batch
	if !decode(w, r, &b) {
		return
	}
	if b.Protocol != Version {
		fail(w, http.StatusBadRequest, Error{Error: "protocol must be 1"})
		return
	}
	if len(b.Events) > MaxBatch {
		fail(w, http.StatusRequestEntityTooLarge, Error{Error: fmt.Sprintf("at most %d events a batch", MaxBatch)})
		return
	}
	evs := make([]Envelope, len(b.Events))
	for i, raw := range b.Events {
		if err := json.Unmarshal(raw, &evs[i]); err != nil {
			fail(w, http.StatusUnprocessableEntity, Error{Error: "event is not an envelope", Index: &i})
			return
		}
		if err := validate(evs[i].Event); err != nil {
			fail(w, http.StatusUnprocessableEntity, Error{Error: err.Error(), Index: &i})
			return
		}
	}
	st, err := h.store(g.Person)
	if err != nil {
		fail(w, http.StatusForbidden, Error{Error: "no store for this token"})
		return
	}
	ack := Ack{Acked: b.Seq}
	ctx := context.WithoutCancel(r.Context()) // a dropped connection mid-batch shouldn't half-write it
	for _, env := range evs {
		e := env.Event
		if !g.Allows(e.Network) || !stored[e.Kind] {
			ack.Ignored++
			continue
		}
		isNew, err := st.AddEvent(ctx, e)
		if err != nil {
			log.Printf("hub: %s: store: %v", g.Person, err)
			fail(w, http.StatusInternalServerError, Error{Error: "could not store the batch"})
			return
		}
		switch {
		case e.Kind == adapter.EventContact, isNew:
			ack.Stored++
		default:
			ack.Duplicates++
		}
	}
	// Counts only: never text, names or addresses.
	log.Printf("hub: %s: batch %d from %s: %d events, %d stored, %d duplicates, %d ignored",
		g.Person, b.Seq, g.TokenID, len(evs), ack.Stored, ack.Duplicates, ack.Ignored)
	reply(w, ack)
}

func (h *Hub) status(w http.ResponseWriter, r *http.Request, g Grant) {
	var s Status
	if !decode(w, r, &s) {
		return
	}
	if s.Protocol != Version || s.Account == "" || !States[s.State] {
		fail(w, http.StatusBadRequest, Error{Error: "protocol 1, an account and a known state are required"})
		return
	}
	if s.Time.IsZero() {
		s.Time = time.Now().UTC()
	}
	h.writeStatus(g.Person, func(f *statusFile) {
		f.Accounts[g.TokenID+":"+s.Account] = accountStatus{State: s.State, Error: clip(s.Error, 300), History: s.History, At: s.Time}
		if c, ok := f.Connectors[g.TokenID]; ok {
			c.Seen = time.Now().UTC()
			f.Connectors[g.TokenID] = c
		}
	})
	reply(w, struct{}{})
}

type accountStatus struct {
	State   string    `json:"state"`
	Error   string    `json:"error,omitempty"`
	History int       `json:"history,omitempty"`
	At      time.Time `json:"at"`
}

type connectorStatus struct {
	Name     string    `json:"name"`
	Software string    `json:"software"`
	Platform string    `json:"platform"`
	Accounts int       `json:"accounts"`
	Seen     time.Time `json:"seen"`
}

type statusFile struct {
	Accounts   map[string]accountStatus   `json:"accounts"`
	Connectors map[string]connectorStatus `json:"connectors"`
}

func (h *Hub) writeStatus(person string, change func(*statusFile)) {
	h.files.Lock()
	defer h.files.Unlock()
	path := filepath.Join(h.Root, person, StatusFile)
	var f statusFile
	if raw, err := os.ReadFile(path); err == nil {
		_ = json.Unmarshal(raw, &f)
	}
	if f.Accounts == nil {
		f.Accounts = map[string]accountStatus{}
	}
	if f.Connectors == nil {
		f.Connectors = map[string]connectorStatus{}
	}
	change(&f)
	raw, _ := json.MarshalIndent(f, "", "  ")
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, raw, 0o600); err != nil {
		log.Printf("hub: %s: status: %v", person, err)
		return
	}
	if err := os.Rename(tmp, path); err != nil {
		log.Printf("hub: %s: status: %v", person, err)
	}
}

func clip(s string, n int) string {
	s = strings.TrimSpace(s)
	if len(s) > n {
		return s[:n]
	}
	return s
}
