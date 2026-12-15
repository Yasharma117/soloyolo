// Package seal keeps an account's keys (a WhatsApp device store, a Telegram session) encrypted at rest, so a
// copy of the disk is useless without the key service.
//
// Envelope encryption: each sealed file has its own random 256-bit data key (DEK). The data is encrypted with
// AES-256-GCM under the DEK; the DEK is stored only wrapped by a key service that lives somewhere else (a cloud
// KMS, Vault's transit engine, or `connectord keyservice` on another machine). The plaintext DEK is asked for
// once, when the account opens, and is held in memory only. Both layers bind a context string (the person and
// account), so a wrapped key copied from one person's file doesn't open another's.
//
// Turned on by SOLOYOLO_KEY_SERVICE (see FromEnv). Without it nothing changes: keys stay in plain files, as on
// a Mac, where the disk is the owner's own.
package seal

import (
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sync"
)

// KeyService wraps and unwraps data keys. Implementations: file (development only), the soloyolo key service
// protocol over HTTPS, Vault/OpenBao transit, Google Cloud KMS. The context must match on unwrap.
type KeyService interface {
	Wrap(ctx context.Context, dek []byte, keyContext string) (wrapped []byte, err error)
	Unwrap(ctx context.Context, wrapped []byte, keyContext string) (dek []byte, err error)
	Name() string // for logs and status: which service, never a secret
}

// ErrNotSealed: there is no sealed file yet.
var ErrNotSealed = errors.New("seal: no sealed file")

const version = 1

type envelope struct {
	V       int    `json:"v"`
	Service string `json:"service"` // which key service wrapped the DEK, so a mix-up is a clear error
	Context string `json:"context"`
	Wrapped []byte `json:"wrapped"` // the DEK, wrapped
	Nonce   []byte `json:"nonce"`
	Data    []byte `json:"data"` // AES-256-GCM(DEK, nonce, plaintext, aad)
}

func aad(keyContext string) []byte { return []byte("soloyolo-seal-v1\x00" + keyContext) }

// Box is one sealed file. Open unwraps its DEK (once) and returns the plaintext; Save encrypts with the same DEK.
// Safe for concurrent use.
type Box struct {
	ks         KeyService
	path       string
	keyContext string

	mu      sync.Mutex
	dek     []byte
	wrapped []byte
}

func NewBox(ks KeyService, path, keyContext string) *Box {
	return &Box{ks: ks, path: path, keyContext: keyContext}
}

func (b *Box) Path() string { return b.path }

// Exists reports whether a sealed file is on disk.
func (b *Box) Exists() bool {
	_, err := os.Stat(b.path)
	return err == nil
}

// Open reads and decrypts the sealed file. ErrNotSealed if there is none.
func (b *Box) Open(ctx context.Context) ([]byte, error) {
	raw, err := os.ReadFile(b.path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, ErrNotSealed
	} else if err != nil {
		return nil, err
	}
	var env envelope
	if err := json.Unmarshal(raw, &env); err != nil || env.V != version {
		return nil, fmt.Errorf("seal: %s isn't a sealed file this version reads", filepath.Base(b.path))
	}
	if env.Context != b.keyContext {
		return nil, fmt.Errorf("seal: %s belongs to %q, not %q", filepath.Base(b.path), env.Context, b.keyContext)
	}
	if env.Service != b.ks.Name() {
		return nil, fmt.Errorf("seal: %s was sealed with %s, but this key service is %s", filepath.Base(b.path), env.Service, b.ks.Name())
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.dek == nil {
		dek, err := b.ks.Unwrap(ctx, env.Wrapped, b.keyContext)
		if err != nil {
			return nil, fmt.Errorf("seal: key service %s: %w", b.ks.Name(), err)
		}
		if len(dek) != 32 {
			return nil, errors.New("seal: key service returned a key of the wrong size")
		}
		b.dek, b.wrapped = dek, env.Wrapped
	}
	gcm, err := newGCM(b.dek)
	if err != nil {
		return nil, err
	}
	plain, err := gcm.Open(nil, env.Nonce, env.Data, aad(b.keyContext))
	if err != nil {
		return nil, fmt.Errorf("seal: %s doesn't decrypt (tampered, or another key)", filepath.Base(b.path))
	}
	return plain, nil
}

// Save encrypts data and replaces the sealed file atomically. The first Save of a new box makes a DEK and asks
// the key service to wrap it.
func (b *Box) Save(ctx context.Context, data []byte) error {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.dek == nil {
		dek := make([]byte, 32)
		if _, err := io.ReadFull(rand.Reader, dek); err != nil {
			return err
		}
		wrapped, err := b.ks.Wrap(ctx, dek, b.keyContext)
		if err != nil {
			return fmt.Errorf("seal: key service %s: %w", b.ks.Name(), err)
		}
		b.dek, b.wrapped = dek, wrapped
	}
	gcm, err := newGCM(b.dek)
	if err != nil {
		return err
	}
	nonce := make([]byte, gcm.NonceSize())
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return err
	}
	out, err := json.Marshal(envelope{V: version, Service: b.ks.Name(), Context: b.keyContext, Wrapped: b.wrapped,
		Nonce: nonce, Data: gcm.Seal(nil, nonce, data, aad(b.keyContext))})
	if err != nil {
		return err
	}
	if err := os.MkdirAll(filepath.Dir(b.path), 0o700); err != nil {
		return err
	}
	tmp, err := os.CreateTemp(filepath.Dir(b.path), ".seal-*")
	if err != nil {
		return err
	}
	defer os.Remove(tmp.Name())
	if _, err := tmp.Write(out); err != nil {
		tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), b.path)
}

// Wipe deletes the sealed file and forgets the DEK.
func (b *Box) Wipe() error {
	b.mu.Lock()
	defer b.mu.Unlock()
	for i := range b.dek {
		b.dek[i] = 0
	}
	b.dek, b.wrapped = nil, nil
	if err := os.Remove(b.path); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	return nil
}

func newGCM(key []byte) (cipher.AEAD, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	return cipher.NewGCM(block)
}

// wrapLocal and unwrapLocal are AES-256-GCM key wrapping with a master key: the file backend and the key
// service server share them.
func wrapLocal(master, dek []byte, keyContext string) ([]byte, error) {
	gcm, err := newGCM(master)
	if err != nil {
		return nil, err
	}
	nonce := make([]byte, gcm.NonceSize())
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return nil, err
	}
	return gcm.Seal(nonce, nonce, dek, aad(keyContext)), nil
}

func unwrapLocal(master, wrapped []byte, keyContext string) ([]byte, error) {
	gcm, err := newGCM(master)
	if err != nil {
		return nil, err
	}
	if len(wrapped) < gcm.NonceSize() {
		return nil, errors.New("wrapped key too short")
	}
	dek, err := gcm.Open(nil, wrapped[:gcm.NonceSize()], wrapped[gcm.NonceSize():], aad(keyContext))
	if err != nil {
		return nil, errors.New("wrapped key doesn't open with this master key and context")
	}
	return dek, nil
}
