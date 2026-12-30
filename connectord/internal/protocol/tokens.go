package protocol

import (
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"sync"
	"time"
)

// PersonID is what a person's folder may be called.
var PersonID = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,31}$`)

// TokenFile is where a person's connector tokens are kept (hashes only), beside their store.
const TokenFile = "connector-tokens.json"

// Grant is what a connector token allows.
type Grant struct {
	Person   string
	TokenID  string
	Name     string
	Networks []string // empty: any network
}

// Allows reports whether this token may send events for network.
func (g Grant) Allows(network string) bool {
	return len(g.Networks) == 0 || slices.Contains(g.Networks, network)
}

type tokenEntry struct {
	ID       string   `json:"id"`
	Name     string   `json:"name"`
	Hash     string   `json:"hash"`
	Networks []string `json:"networks"`
}

// Tokens finds the person a connector token belongs to by reading every users/<person>/connector-tokens.json
// under root. The files are written by `python -m spike cloud connector-token`; this only reads them, and
// rereads at most every refresh, so a revoked token stops working within seconds.
type Tokens struct {
	Root    string
	Refresh time.Duration

	mu      sync.Mutex
	loaded  time.Time
	byHash  map[string]Grant
	lastErr error
}

func Hash(token string) string {
	sum := sha256.Sum256([]byte(token))
	return hex.EncodeToString(sum[:])
}

// Lookup returns the grant for a bearer token, if any.
func (t *Tokens) Lookup(token string) (Grant, bool) {
	token = strings.TrimSpace(token)
	if len(token) < 20 {
		return Grant{}, false
	}
	h := Hash(token)
	t.mu.Lock()
	defer t.mu.Unlock()
	refresh := t.Refresh
	if refresh == 0 {
		refresh = 5 * time.Second
	}
	if t.byHash == nil || time.Since(t.loaded) > refresh {
		t.load()
	}
	for k, g := range t.byHash {
		if subtle.ConstantTimeCompare([]byte(k), []byte(h)) == 1 {
			return g, true
		}
	}
	return Grant{}, false
}

func (t *Tokens) load() {
	t.loaded = time.Now()
	out := map[string]Grant{}
	dirs, err := os.ReadDir(t.Root)
	t.lastErr = err
	for _, d := range dirs {
		if !d.IsDir() || !PersonID.MatchString(d.Name()) {
			continue
		}
		raw, err := os.ReadFile(filepath.Join(t.Root, d.Name(), TokenFile))
		if err != nil {
			continue
		}
		var f struct {
			Tokens []tokenEntry `json:"tokens"`
		}
		if json.Unmarshal(raw, &f) != nil {
			continue
		}
		for _, e := range f.Tokens {
			if len(e.Hash) != 64 {
				continue
			}
			out[strings.ToLower(e.Hash)] = Grant{Person: d.Name(), TokenID: e.ID, Name: e.Name, Networks: e.Networks}
		}
	}
	t.byHash = out
}
