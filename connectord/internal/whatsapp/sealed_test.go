package whatsapp

import (
	"bytes"
	"context"
	"crypto/rand"
	"errors"
	"os"
	"path/filepath"
	"testing"

	"go.mau.fi/whatsmeow"
	"go.mau.fi/whatsmeow/proto/waAdv"
	"go.mau.fi/whatsmeow/types"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
)

// A made-up account: the number is from the range India keeps for fiction and tests.
func TestSealedKeysLeaveNoPlaintextAndLogoutWipes(t *testing.T) {
	ctx := context.Background()
	dir := t.TempDir()
	key := make([]byte, 32)
	rand.Read(key)
	keyFile := filepath.Join(t.TempDir(), "master.key")
	os.WriteFile(keyFile, key, 0o600)
	t.Setenv("SOLOYOLO_KEY_SERVICE", "file:"+keyFile)

	a1, _ := New("asha", dir)
	cli, err := a1.(*Adapter).ensureClient(ctx)
	if err != nil {
		t.Fatal(err)
	}
	jid := types.NewADJID("919800000000", 0, 7)
	cli.Store.ID = &jid
	cli.Store.PushName = "Asha made-up"
	cli.Store.Account = &waAdv.ADVSignedDeviceIdentity{Details: []byte("made-up"), AccountSignature: make([]byte, 64), AccountSignatureKey: make([]byte, 32), DeviceSignature: make([]byte, 64)}
	if err := cli.Store.Save(ctx); err != nil {
		t.Fatal(err)
	}
	if err := a1.Close(); err != nil {
		t.Fatal(err)
	}
	files, _ := filepath.Glob(filepath.Join(dir, "*"))
	if len(files) != 1 || filepath.Base(files[0]) != "asha.keys.sealed" {
		t.Fatalf("files on disk: %v", files)
	}
	raw, _ := os.ReadFile(files[0])
	if bytes.Contains(raw, []byte("919800000000")) || bytes.Contains(raw, cli.Store.NoiseKey.Priv[:]) {
		t.Fatal("key material or number in the sealed file")
	}

	// Without the key service the copy is useless, and the adapter says why.
	t.Setenv("SOLOYOLO_KEY_SERVICE", "")
	if _, err := New("asha", dir); err != nil {
		t.Fatal(err)
	}
	a0, _ := New("asha", dir)
	if _, err := a0.(*Adapter).ensureClient(ctx); err == nil {
		t.Fatal("opened sealed keys without a key service")
	}
	t.Setenv("SOLOYOLO_KEY_SERVICE", "file:"+keyFile)

	a2, _ := New("asha", dir)
	cli2, err := a2.(*Adapter).ensureClient(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if cli2.Store.ID == nil || cli2.Store.ID.User != "919800000000" || !bytes.Equal(cli2.Store.NoiseKey.Priv[:], cli.Store.NoiseKey.Priv[:]) {
		t.Fatalf("keys didn't come back: %v", cli2.Store.ID)
	}

	// Logout tells WhatsApp (faked here) and wipes; a failed unlink still wipes and says so.
	old := unlink
	defer func() { unlink = old }()
	unlink = func(context.Context, *whatsmeow.Client) error { return errors.New("offline") }
	err = a2.(adapter.LogoutAdapter).Logout(ctx)
	if !errors.Is(err, adapter.ErrWipedNotUnlinked) {
		t.Fatalf("logout: %v", err)
	}
	if files, _ := filepath.Glob(filepath.Join(dir, "*")); len(files) != 0 {
		t.Fatalf("left after logout: %v", files)
	}
}

func TestLogoutWipesPlainKeys(t *testing.T) {
	ctx := context.Background()
	dir := t.TempDir()
	t.Setenv("SOLOYOLO_KEY_SERVICE", "")
	a, _ := New("ravi", dir)
	if _, err := a.(*Adapter).ensureClient(ctx); err != nil {
		t.Fatal(err)
	}
	called := false
	old := unlink
	defer func() { unlink = old }()
	unlink = func(context.Context, *whatsmeow.Client) error { called = true; return nil }
	if err := a.(adapter.LogoutAdapter).Logout(ctx); err != nil {
		t.Fatal(err)
	}
	if called {
		t.Fatal("asked WhatsApp to unlink a device that was never linked")
	}
	if files, _ := filepath.Glob(filepath.Join(dir, "*")); len(files) != 0 {
		t.Fatalf("left after logout: %v", files)
	}
}
