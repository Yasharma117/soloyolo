package seal

import (
	"bytes"
	"context"
	"crypto/rand"
	"database/sql"
	"encoding/base64"
	"encoding/json"
	"log"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func masterFile(t *testing.T) string {
	t.Helper()
	k := make([]byte, 32)
	rand.Read(k)
	p := filepath.Join(t.TempDir(), "master.key")
	if err := os.WriteFile(p, k, 0o600); err != nil {
		t.Fatal(err)
	}
	return p
}

func TestBoxRoundTripAndRefusals(t *testing.T) {
	ctx := context.Background()
	ks, err := Open("file:" + masterFile(t))
	if err != nil {
		t.Fatal(err)
	}
	dir := t.TempDir()
	path := filepath.Join(dir, "asha-wa.sealed")
	secret := []byte("made-up device keys for asha")
	b := NewBox(ks, path, "asha/whatsapp-1")
	if err := b.Save(ctx, secret); err != nil {
		t.Fatal(err)
	}
	raw, _ := os.ReadFile(path)
	if bytes.Contains(raw, secret) || bytes.Contains(raw, []byte(base64.StdEncoding.EncodeToString(secret))) {
		t.Fatal("plaintext on disk")
	}
	got, err := NewBox(ks, path, "asha/whatsapp-1").Open(ctx)
	if err != nil || !bytes.Equal(got, secret) {
		t.Fatalf("reopen: %q %v", got, err)
	}

	// Another person's context: refused before any unwrap.
	if _, err := NewBox(ks, path, "ravi/whatsapp-1").Open(ctx); err == nil {
		t.Fatal("opened with another person's context")
	}
	// A copied disk with another master key: the wrapped DEK doesn't open.
	other, _ := Open("file:" + masterFile(t))
	if _, err := NewBox(other, path, "asha/whatsapp-1").Open(ctx); err == nil {
		t.Fatal("opened with another master key")
	}
	// Tampering: flip a byte of the ciphertext.
	var env envelope
	json.Unmarshal(raw, &env)
	env.Data[0] ^= 1
	bad, _ := json.Marshal(env)
	os.WriteFile(path, bad, 0o600)
	if _, err := NewBox(ks, path, "asha/whatsapp-1").Open(ctx); err == nil {
		t.Fatal("tampered file opened")
	}
	// A wrapped key moved into another person's file: the context check and the aad both refuse it.
	env.Context = "ravi/whatsapp-1"
	moved, _ := json.Marshal(env)
	os.WriteFile(path, moved, 0o600)
	if _, err := NewBox(ks, path, "ravi/whatsapp-1").Open(ctx); err == nil {
		t.Fatal("a key moved between people opened")
	}
	if err := b.Wipe(); err != nil || b.Exists() {
		t.Fatalf("wipe: %v", err)
	}
	if _, err := b.Open(ctx); err != ErrNotSealed {
		t.Fatalf("after wipe: %v", err)
	}
}

func TestKeyServiceServer(t *testing.T) {
	ctx := context.Background()
	master, _ := ReadMasterKey(masterFile(t))
	var logs bytes.Buffer
	allow, _ := ParseAllow("127.0.0.1")
	srv := &Server{Master: master, Token: strings.Repeat("t", 32), Allow: allow, Log: log.New(&logs, "", 0), MaxUnwraps: 2}
	ts := httptest.NewServer(srv)
	defer ts.Close()

	if _, err := openRemote(ts.URL, "short"); err == nil {
		t.Fatal("accepted a short token")
	}
	if _, err := openRemote("http://keys.example.com", strings.Repeat("t", 32)); err == nil {
		t.Fatal("accepted plain http to another machine")
	}
	ks, err := openRemote(ts.URL, strings.Repeat("t", 32))
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "k.sealed")
	if err := NewBox(ks, path, "asha/whatsapp-1").Save(ctx, []byte("keys")); err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 2; i++ {
		if got, err := NewBox(ks, path, "asha/whatsapp-1").Open(ctx); err != nil || string(got) != "keys" {
			t.Fatalf("open %d: %q %v", i, got, err)
		}
	}
	if _, err := NewBox(ks, path, "asha/whatsapp-1").Open(ctx); err == nil || !strings.Contains(err.Error(), "429") {
		t.Fatalf("third unwrap in a minute: %v", err)
	}
	wrong, _ := openRemote(ts.URL, strings.Repeat("x", 32))
	if _, err := NewBox(wrong, path, "asha/whatsapp-1").Open(ctx); err == nil || !strings.Contains(err.Error(), "401") {
		t.Fatalf("wrong token: %v", err)
	}
	srv.Allow, _ = ParseAllow("10.0.0.0/8")
	if _, err := ks.Wrap(ctx, make([]byte, 32), "asha/whatsapp-1"); err == nil || !strings.Contains(err.Error(), "403") {
		t.Fatalf("address not allowed: %v", err)
	}
	l := logs.String()
	if !strings.Contains(l, `unwrapped a key for "asha/whatsapp-1"`) || !strings.Contains(l, "bad token") || !strings.Contains(l, "not allowed") {
		t.Fatalf("log: %s", l)
	}
	if strings.Contains(l, "keys") && !strings.Contains(l, "a key") {
		t.Fatalf("log holds data: %s", l)
	}
	if _, err := ParseAllow("not-an-address"); err == nil {
		t.Fatal("ParseAllow accepted junk")
	}
	if got, _ := ParseAllow("203.0.113.7, 2001:db8::/32"); len(got) != 2 || !got[0].Contains(net.ParseIP("203.0.113.7")) {
		t.Fatalf("ParseAllow: %v", got)
	}
}

func TestVaultAndGCP(t *testing.T) {
	ctx := context.Background()
	// A fake Vault transit: base64 in, "vault:v1:" + reversed base64 out.
	vault := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("X-Vault-Token") != "vt" {
			w.WriteHeader(403)
			return
		}
		var in map[string]string
		json.NewDecoder(r.Body).Decode(&in)
		switch r.URL.Path {
		case "/v1/transit/encrypt/soloyolo":
			json.NewEncoder(w).Encode(map[string]any{"data": map[string]string{"ciphertext": "vault:v1:" + in["plaintext"]}})
		case "/v1/transit/decrypt/soloyolo":
			json.NewEncoder(w).Encode(map[string]any{"data": map[string]string{"plaintext": strings.TrimPrefix(in["ciphertext"], "vault:v1:")}})
		default:
			w.WriteHeader(404)
		}
	}))
	defer vault.Close()
	v, err := openVault(vault.URL+"/transit/soloyolo", "vt")
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "v.sealed")
	if err := NewBox(v, path, "asha/whatsapp-1").Save(ctx, []byte("vault keys")); err != nil {
		t.Fatal(err)
	}
	if got, err := NewBox(v, path, "asha/whatsapp-1").Open(ctx); err != nil || string(got) != "vault keys" {
		t.Fatalf("vault: %q %v", got, err)
	}
	if _, err := openVault("https://vault.example.com/onlyone", "vt"); err == nil {
		t.Fatal("accepted a vault address without a key name")
	}

	// A fake Cloud KMS that checks the aad, and a fake metadata server.
	kms := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer meta-token" {
			w.WriteHeader(401)
			return
		}
		var in map[string][]byte
		json.NewDecoder(r.Body).Decode(&in)
		if string(in["additionalAuthenticatedData"]) != "asha/whatsapp-1" {
			w.WriteHeader(400)
			return
		}
		if strings.HasSuffix(r.URL.Path, ":encrypt") {
			json.NewEncoder(w).Encode(map[string][]byte{"ciphertext": append([]byte("kms:"), in["plaintext"]...)})
		} else {
			json.NewEncoder(w).Encode(map[string][]byte{"plaintext": bytes.TrimPrefix(in["ciphertext"], []byte("kms:"))})
		}
	}))
	defer kms.Close()
	meta := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Metadata-Flavor") != "Google" {
			w.WriteHeader(403)
			return
		}
		w.Write([]byte(`{"access_token":"meta-token","expires_in":3600}`))
	}))
	defer meta.Close()
	gcpMeta, gcpCached = meta.URL, ""
	ks, err := Open("gcpkms:projects/p/locations/l/keyRings/r/cryptoKeys/k")
	if err != nil {
		t.Fatal(err)
	}
	g := ks.(*gcpKMS)
	g.base = kms.URL + "/v1/"
	path = filepath.Join(t.TempDir(), "g.sealed")
	if err := NewBox(g, path, "asha/whatsapp-1").Save(ctx, []byte("gcp keys")); err != nil {
		t.Fatal(err)
	}
	if got, err := NewBox(g, path, "asha/whatsapp-1").Open(ctx); err != nil || string(got) != "gcp keys" {
		t.Fatalf("gcp: %q %v", got, err)
	}
	if _, err := Open("gcpkms:not-a-key"); err == nil {
		t.Fatal("accepted a bad KMS key name")
	}
	if _, err := Open("ftp://x"); err == nil {
		t.Fatal("accepted an unknown scheme")
	}
}

func TestSealedDB(t *testing.T) {
	ctx := context.Background()
	ks, _ := Open("file:" + masterFile(t))
	dir := t.TempDir()
	plain := filepath.Join(dir, "acct.keys.db")

	// An older plain store is moved in, sealed and deleted.
	p, _ := sql.Open("sqlite", "file:"+plain)
	p.Exec("CREATE TABLE device(jid TEXT, secret TEXT)")
	p.Exec("INSERT INTO device VALUES ('919800000000@s.whatsapp.net', 'made-up-identity-key')")
	p.Close()
	box := NewBox(ks, filepath.Join(dir, "acct.keys.sealed"), "asha/whatsapp-1")
	d, err := OpenDB(ctx, box, plain, "_pragma=foreign_keys(1)")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(plain); !os.IsNotExist(err) {
		t.Fatal("plain store still on disk")
	}
	// Writes from the pool are visible to every connection and survive a save and reopen.
	if _, err := d.DB.Exec("INSERT INTO device VALUES ('second', 'another-made-up-key')"); err != nil {
		t.Fatal(err)
	}
	go d.Keep(ctx, 10*time.Millisecond, nil)
	time.Sleep(50 * time.Millisecond)
	if err := d.Close(ctx); err != nil {
		t.Fatal(err)
	}
	raw, _ := os.ReadFile(box.Path())
	if bytes.Contains(raw, []byte("made-up-identity-key")) || bytes.Contains(raw, []byte("SQLite format")) {
		t.Fatal("plaintext in the sealed file")
	}
	for _, f := range mustGlob(t, dir) {
		if b, _ := os.ReadFile(f); bytes.Contains(b, []byte("made-up-identity-key")) {
			t.Fatalf("plaintext in %s", f)
		}
	}
	d2, err := OpenDB(ctx, NewBox(ks, box.Path(), "asha/whatsapp-1"), plain, "")
	if err != nil {
		t.Fatal(err)
	}
	var n int
	if err := d2.DB.QueryRow("SELECT count(*) FROM device").Scan(&n); err != nil || n != 2 {
		t.Fatalf("after reopen: %d %v", n, err)
	}
	// Without the key service the sealed file is useless.
	other, _ := Open("file:" + masterFile(t))
	if _, err := OpenDB(ctx, NewBox(other, box.Path(), "asha/whatsapp-1"), "", ""); err == nil {
		t.Fatal("opened with another master key")
	}
	if err := d2.Wipe(); err != nil {
		t.Fatal(err)
	}
	if left := mustGlob(t, dir); len(left) != 0 {
		t.Fatalf("left after wipe: %v", left)
	}
}

func mustGlob(t *testing.T, dir string) []string {
	m, err := filepath.Glob(filepath.Join(dir, "*"))
	if err != nil {
		t.Fatal(err)
	}
	return m
}
