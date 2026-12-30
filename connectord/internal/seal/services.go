package seal

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// FromEnv opens the key service named by SOLOYOLO_KEY_SERVICE, or returns nil when sealing is off.
//
//	file:/path/master.key                       development only: the master key is a file on this machine
//	https://keys.example.com                    `connectord keyservice` on another machine (token: SOLOYOLO_KEY_SERVICE_TOKEN)
//	vault+https://vault.example.com/transit/soloyolo   Vault or OpenBao transit: mount, then key name (token: VAULT_TOKEN)
//	gcpkms:projects/P/locations/L/keyRings/R/cryptoKeys/K   Google Cloud KMS, as the VM's own service account
func FromEnv() (KeyService, error) {
	spec := strings.TrimSpace(os.Getenv("SOLOYOLO_KEY_SERVICE"))
	if spec == "" {
		return nil, nil
	}
	return Open(spec)
}

// Open parses a key service spec (see FromEnv).
func Open(spec string) (KeyService, error) {
	switch {
	case strings.HasPrefix(spec, "file:"):
		return openFile(strings.TrimPrefix(spec, "file:"))
	case strings.HasPrefix(spec, "vault+"):
		return openVault(strings.TrimPrefix(spec, "vault+"), os.Getenv("VAULT_TOKEN"))
	case strings.HasPrefix(spec, "gcpkms:"):
		name := strings.TrimPrefix(spec, "gcpkms:")
		if !strings.HasPrefix(name, "projects/") || !strings.Contains(name, "/cryptoKeys/") {
			return nil, errors.New("seal: gcpkms: wants projects/P/locations/L/keyRings/R/cryptoKeys/K")
		}
		return &gcpKMS{key: name, base: "https://cloudkms.googleapis.com/v1/", token: gcpToken}, nil
	case strings.HasPrefix(spec, "https://"), strings.HasPrefix(spec, "http://"):
		return openRemote(spec, os.Getenv("SOLOYOLO_KEY_SERVICE_TOKEN"))
	}
	return nil, fmt.Errorf("seal: unknown key service %q (file:, https://, vault+https://, gcpkms:)", spec)
}

var client = &http.Client{Timeout: 15 * time.Second}

// --- file: development only --------------------------------------------------------------------------------
type fileKS struct{ master []byte }

// ReadMasterKey reads a 256-bit key: 32 raw bytes, or 64 hex characters, or base64.
func ReadMasterKey(path string) ([]byte, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if len(raw) == 32 {
		return raw, nil
	}
	s := strings.TrimSpace(string(raw))
	if k, err := hex.DecodeString(s); err == nil && len(k) == 32 {
		return k, nil
	}
	if k, err := base64.StdEncoding.DecodeString(s); err == nil && len(k) == 32 {
		return k, nil
	}
	return nil, fmt.Errorf("seal: %s isn't a 256-bit key (32 bytes, 64 hex characters or base64)", path)
}

// NewMasterKey writes 32 random bytes, hex encoded, to path (mode 0600). It never overwrites.
func NewMasterKey(path string) error {
	k := make([]byte, 32)
	if _, err := rand.Read(k); err != nil {
		return err
	}
	if err := os.MkdirAll(filepath.Dir(path), 0o700); err != nil {
		return err
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return err
	}
	if _, err := f.WriteString(hex.EncodeToString(k) + "\n"); err != nil {
		f.Close()
		return err
	}
	return f.Close()
}

func openFile(path string) (KeyService, error) {
	k, err := ReadMasterKey(path)
	if err != nil {
		return nil, err
	}
	return &fileKS{master: k}, nil
}

func (f *fileKS) Name() string { return "file" }
func (f *fileKS) Wrap(_ context.Context, dek []byte, c string) ([]byte, error) {
	return wrapLocal(f.master, dek, c)
}
func (f *fileKS) Unwrap(_ context.Context, w []byte, c string) ([]byte, error) {
	return unwrapLocal(f.master, w, c)
}

// --- the soloyolo key service (cmd/connectord keyservice; server.go) -----------------------------------------
type remoteKS struct {
	base, token, host string
}

func openRemote(raw, token string) (KeyService, error) {
	u, err := url.Parse(raw)
	if err != nil || u.Host == "" {
		return nil, fmt.Errorf("seal: bad key service address %q", raw)
	}
	if u.Scheme == "http" && !loopback(u.Hostname()) {
		return nil, errors.New("seal: the key service must be https:// (plain http only to this machine)")
	}
	if len(token) < 20 {
		return nil, errors.New("seal: set SOLOYOLO_KEY_SERVICE_TOKEN (the key service's token)")
	}
	return &remoteKS{base: strings.TrimRight(raw, "/"), token: token, host: u.Host}, nil
}

func loopback(host string) bool {
	if host == "localhost" {
		return true
	}
	ip := net.ParseIP(host)
	return ip != nil && ip.IsLoopback()
}

func (r *remoteKS) Name() string { return "soloyolo:" + r.host }

type wrapReq struct {
	Context   string `json:"context"`
	Plaintext []byte `json:"plaintext,omitempty"`
	Wrapped   []byte `json:"wrapped,omitempty"`
}
type wrapResp struct {
	Plaintext []byte `json:"plaintext,omitempty"`
	Wrapped   []byte `json:"wrapped,omitempty"`
}

func (r *remoteKS) call(ctx context.Context, path string, in wrapReq) (wrapResp, error) {
	var out wrapResp
	err := postJSON(ctx, r.base+path, map[string]string{"Authorization": "Bearer " + r.token}, in, &out)
	return out, err
}

func (r *remoteKS) Wrap(ctx context.Context, dek []byte, c string) ([]byte, error) {
	out, err := r.call(ctx, "/v1/wrap", wrapReq{Context: c, Plaintext: dek})
	return out.Wrapped, err
}

func (r *remoteKS) Unwrap(ctx context.Context, w []byte, c string) ([]byte, error) {
	out, err := r.call(ctx, "/v1/unwrap", wrapReq{Context: c, Wrapped: w})
	return out.Plaintext, err
}

// --- Vault / OpenBao transit ---------------------------------------------------------------------------------
type vaultKS struct {
	addr, mount, key, token string
}

func openVault(raw, token string) (KeyService, error) {
	u, err := url.Parse(raw)
	if err != nil || u.Host == "" {
		return nil, fmt.Errorf("seal: bad Vault address %q", raw)
	}
	if u.Scheme != "https" && !loopback(u.Hostname()) {
		return nil, errors.New("seal: Vault must be https://")
	}
	parts := strings.Split(strings.Trim(u.Path, "/"), "/")
	if len(parts) != 2 || parts[0] == "" || parts[1] == "" {
		return nil, errors.New("seal: vault+https://host/<transit mount>/<key name>")
	}
	if token == "" {
		return nil, errors.New("seal: set VAULT_TOKEN")
	}
	return &vaultKS{addr: u.Scheme + "://" + u.Host, mount: parts[0], key: parts[1], token: token}, nil
}

func (v *vaultKS) Name() string {
	return "vault:" + strings.TrimPrefix(v.addr, "https://") + "/" + v.mount + "/" + v.key
}

// The DEK is bound to its context by the sealed file's own encryption (aad), so Vault only has to keep the
// master key. Vault's ciphertext ("vault:v1:...") is stored as the wrapped bytes.
func (v *vaultKS) Wrap(ctx context.Context, dek []byte, _ string) ([]byte, error) {
	var out struct {
		Data struct {
			Ciphertext string `json:"ciphertext"`
		} `json:"data"`
	}
	err := postJSON(ctx, fmt.Sprintf("%s/v1/%s/encrypt/%s", v.addr, v.mount, v.key), map[string]string{"X-Vault-Token": v.token},
		map[string]string{"plaintext": base64.StdEncoding.EncodeToString(dek)}, &out)
	if err == nil && out.Data.Ciphertext == "" {
		err = errors.New("Vault returned no ciphertext")
	}
	return []byte(out.Data.Ciphertext), err
}

func (v *vaultKS) Unwrap(ctx context.Context, w []byte, _ string) ([]byte, error) {
	var out struct {
		Data struct {
			Plaintext string `json:"plaintext"`
		} `json:"data"`
	}
	if err := postJSON(ctx, fmt.Sprintf("%s/v1/%s/decrypt/%s", v.addr, v.mount, v.key), map[string]string{"X-Vault-Token": v.token},
		map[string]string{"ciphertext": string(w)}, &out); err != nil {
		return nil, err
	}
	return base64.StdEncoding.DecodeString(out.Data.Plaintext)
}

// --- Google Cloud KMS, as the VM's service account ---------------------------------------------------------
// No credential is stored on disk: the access token comes from the metadata server, which answers only on the
// VM itself, so a copy of the disk elsewhere can't ask KMS for anything.
type gcpKMS struct {
	key, base string
	token     func(context.Context) (string, error)
}

func (g *gcpKMS) Name() string { return "gcpkms:" + g.key }

func (g *gcpKMS) Wrap(ctx context.Context, dek []byte, c string) ([]byte, error) {
	var out struct {
		Ciphertext []byte `json:"ciphertext"`
	}
	err := g.call(ctx, ":encrypt", map[string]any{"plaintext": dek, "additionalAuthenticatedData": []byte(c)}, &out)
	return out.Ciphertext, err
}

func (g *gcpKMS) Unwrap(ctx context.Context, w []byte, c string) ([]byte, error) {
	var out struct {
		Plaintext []byte `json:"plaintext"`
	}
	err := g.call(ctx, ":decrypt", map[string]any{"ciphertext": w, "additionalAuthenticatedData": []byte(c)}, &out)
	return out.Plaintext, err
}

func (g *gcpKMS) call(ctx context.Context, verb string, in, out any) error {
	tok, err := g.token(ctx)
	if err != nil {
		return err
	}
	return postJSON(ctx, g.base+g.key+verb, map[string]string{"Authorization": "Bearer " + tok}, in, out)
}

var (
	gcpMu      sync.Mutex
	gcpCached  string
	gcpExpires time.Time
	gcpMeta    = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
)

func gcpToken(ctx context.Context) (string, error) {
	if t := os.Getenv("GOOGLE_OAUTH_ACCESS_TOKEN"); t != "" { // for trying it from a workstation
		return t, nil
	}
	gcpMu.Lock()
	defer gcpMu.Unlock()
	if gcpCached != "" && time.Now().Before(gcpExpires) {
		return gcpCached, nil
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, gcpMeta, nil)
	if err != nil {
		return "", err
	}
	req.Header.Set("Metadata-Flavor", "Google")
	resp, err := client.Do(req)
	if err != nil {
		return "", fmt.Errorf("no Google metadata server (is this a Google Cloud VM?): %w", err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("Google metadata server answered %d", resp.StatusCode)
	}
	var t struct {
		AccessToken string `json:"access_token"`
		ExpiresIn   int    `json:"expires_in"`
	}
	if err := json.NewDecoder(io.LimitReader(resp.Body, 1<<16)).Decode(&t); err != nil || t.AccessToken == "" {
		return "", errors.New("Google metadata server gave no token")
	}
	gcpCached, gcpExpires = t.AccessToken, time.Now().Add(time.Duration(t.ExpiresIn-60)*time.Second)
	return gcpCached, nil
}

func postJSON(ctx context.Context, u string, headers map[string]string, in, out any) error {
	body, err := json.Marshal(in)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, u, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	resp, err := client.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("answered %d", resp.StatusCode) // never the body: it may echo what was sent
	}
	return json.NewDecoder(io.LimitReader(resp.Body, 1<<20)).Decode(out)
}
