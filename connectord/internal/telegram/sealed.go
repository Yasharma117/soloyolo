package telegram

import (
	"context"
	"errors"
	"os"
	"path/filepath"

	"github.com/gotd/td/session"

	"github.com/yasharma117/soloyolo/connectord/internal/seal"
)

// sealedStorage keeps the Telegram session key sealed on disk (see seal): a copied disk without the key
// service can't sign in as the person.
type sealedStorage struct{ box *seal.Box }

func (s sealedStorage) LoadSession(ctx context.Context) ([]byte, error) {
	b, err := s.box.Open(ctx)
	if errors.Is(err, seal.ErrNotSealed) {
		return nil, session.ErrNotFound
	}
	return b, err
}

func (s sealedStorage) StoreSession(ctx context.Context, data []byte) error {
	return s.box.Save(ctx, data)
}

func (a *Adapter) sealedPath() string { return filepath.Join(a.dataDir, a.accountID+".session.sealed") }

func (a *Adapter) keyContext() string {
	if p := os.Getenv("SOLOYOLO_KEY_CONTEXT"); p != "" {
		return p + "/" + Network + "/" + a.accountID
	}
	return Network + "/" + a.accountID
}

// sessionStorage picks where the session key lives: sealed when SOLOYOLO_KEY_SERVICE is set (an older plain
// session is moved in and deleted), else a plain 0600 file.
func (a *Adapter) sessionStorage(ctx context.Context) (session.Storage, error) {
	ks, err := seal.FromEnv()
	if err != nil {
		return nil, err
	}
	if ks == nil {
		if _, err := os.Stat(a.sealedPath()); err == nil {
			return nil, errors.New("this Telegram session is sealed: set SOLOYOLO_KEY_SERVICE to open it")
		}
		return &session.FileStorage{Path: a.sessionPath()}, nil // written 0600
	}
	box := seal.NewBox(ks, a.sealedPath(), a.keyContext())
	if !box.Exists() {
		if plain, err := os.ReadFile(a.sessionPath()); err == nil {
			if err := box.Save(ctx, plain); err != nil {
				return nil, err
			}
			os.Remove(a.sessionPath())
		}
	}
	return sealedStorage{box}, nil
}

// Logout ends the session on Telegram's side (it leaves Settings, Devices) and wipes the key here. The key
// is wiped even if Telegram can't be told; the person can then end the session under Devices.
func (a *Adapter) Logout(ctx context.Context) error {
	var tellErr error
	cli, err := a.client(ctx)
	if err != nil {
		tellErr = err
	} else if _, err := cli.Self(ctx); err == nil {
		tellErr = cli.LogOut(ctx)
	}
	a.Close()
	var wipeErr error
	for _, p := range []string{a.sealedPath(), a.sessionPath(), a.statePath()} {
		if err := os.Remove(p); err != nil && !os.IsNotExist(err) {
			wipeErr = err
		}
	}
	if wipeErr != nil {
		return wipeErr
	}
	if tellErr != nil && !errors.Is(tellErr, errNotLinked) {
		return errors.Join(errWipedNotUnlinked, tellErr)
	}
	return nil
}
