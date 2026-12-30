package seal

import (
	"crypto/subtle"
	"encoding/json"
	"io"
	"log"
	"net"
	"net/http"
	"strings"
	"sync"
	"time"
)

// Server is `connectord keyservice`: it holds the master key and wraps or unwraps data keys for the cloud
// server, which keeps only wrapped ones. Run it on a different machine from the one whose keys it guards
// (docs/DEPLOY.md). It answers only callers with the token and, if Allow is set, from those addresses, and
// logs every unwrap (context and caller, never a key), so an unwrap you didn't expect is visible.
type Server struct {
	Master []byte
	Token  string
	Allow  []*net.IPNet // empty: any address with the token
	Log    *log.Logger
	// MaxUnwraps per minute across all callers: a server restarting needs one per account; a thief trying many
	// copied files hits this and shows in the log.
	MaxUnwraps int

	mu     sync.Mutex
	window time.Time
	count  int
}

func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path == "/healthz" {
		w.Write([]byte("ok\n"))
		return
	}
	if r.Method != http.MethodPost || (r.URL.Path != "/v1/wrap" && r.URL.Path != "/v1/unwrap") {
		http.Error(w, "not found", http.StatusNotFound)
		return
	}
	host, _, _ := net.SplitHostPort(r.RemoteAddr)
	if !s.allowed(net.ParseIP(host)) {
		s.logf("refused %s from %s: address not allowed", r.URL.Path, host)
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	tok := strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")
	if len(s.Token) < 20 || subtle.ConstantTimeCompare([]byte(tok), []byte(s.Token)) != 1 {
		s.logf("refused %s from %s: bad token", r.URL.Path, host)
		http.Error(w, "unauthorized", http.StatusUnauthorized)
		return
	}
	var in wrapReq
	if err := json.NewDecoder(io.LimitReader(r.Body, 1<<16)).Decode(&in); err != nil || in.Context == "" {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}
	var out wrapResp
	var err error
	if r.URL.Path == "/v1/wrap" {
		if len(in.Plaintext) != 32 {
			http.Error(w, "bad request", http.StatusBadRequest)
			return
		}
		out.Wrapped, err = wrapLocal(s.Master, in.Plaintext, in.Context)
		s.logf("wrapped a key for %q (from %s)", in.Context, host)
	} else {
		if !s.take() {
			s.logf("refused unwrap for %q from %s: over %d a minute", in.Context, host, s.MaxUnwraps)
			http.Error(w, "too many unwraps", http.StatusTooManyRequests)
			return
		}
		out.Plaintext, err = unwrapLocal(s.Master, in.Wrapped, in.Context)
		s.logf("unwrapped a key for %q (from %s)", in.Context, host)
	}
	if err != nil {
		http.Error(w, "unprocessable", http.StatusUnprocessableEntity)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(out)
}

func (s *Server) allowed(ip net.IP) bool {
	if len(s.Allow) == 0 {
		return true
	}
	for _, n := range s.Allow {
		if ip != nil && n.Contains(ip) {
			return true
		}
	}
	return false
}

func (s *Server) take() bool {
	max := s.MaxUnwraps
	if max <= 0 {
		max = 60
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if now := time.Now(); now.Sub(s.window) > time.Minute {
		s.window, s.count = now, 0
	}
	if s.count >= max {
		return false
	}
	s.count++
	return true
}

func (s *Server) logf(format string, args ...any) {
	if s.Log != nil {
		s.Log.Printf(format, args...)
	}
}

// ParseAllow reads a comma-separated list of addresses or CIDR ranges.
func ParseAllow(list string) ([]*net.IPNet, error) {
	var out []*net.IPNet
	for _, s := range strings.Split(list, ",") {
		s = strings.TrimSpace(s)
		if s == "" {
			continue
		}
		if !strings.Contains(s, "/") {
			if ip := net.ParseIP(s); ip != nil && ip.To4() != nil {
				s += "/32"
			} else {
				s += "/128"
			}
		}
		_, n, err := net.ParseCIDR(s)
		if err != nil {
			return nil, err
		}
		out = append(out, n)
	}
	return out, nil
}
