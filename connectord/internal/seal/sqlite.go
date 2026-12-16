package seal

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"errors"
	"fmt"
	"log"
	"os"
	"strings"
	"sync"
	"time"

	_ "modernc.org/sqlite"
)

// DB is a SQLite database that lives only in memory and is written to disk sealed. Programs use DB.DB as any
// *sql.DB. Its plaintext never touches the disk: it's loaded from the sealed file at open, and Save (run every
// few seconds by Keep, and at Close) writes a new sealed copy when something changed.
type DB struct {
	DB *sql.DB

	box   *Box
	name  string
	pin   *sql.Conn // the memory database lasts while a connection is open
	mu    sync.Mutex
	last  [32]byte
	plain string
}

type serializer interface{ Serialize() ([]byte, error) }
type deserializer interface{ Deserialize([]byte) error }

// OpenDB opens the memory database for box. If the box is empty and plainPath holds an older plain SQLite file,
// that file is moved in, sealed, and deleted. pragmas is a DSN query like "_pragma=foreign_keys(1)".
func OpenDB(ctx context.Context, box *Box, plainPath, pragmas string) (*DB, error) {
	var rnd [8]byte
	rand.Read(rnd[:])
	name := "/soloyolo-" + hex.EncodeToString(rnd[:])
	q := "vfs=memdb"
	if pragmas != "" {
		q += "&" + pragmas
	}
	db, err := sql.Open("sqlite", "file:"+name+"?"+q)
	if err != nil {
		return nil, err
	}
	pin, err := db.Conn(ctx)
	if err != nil {
		db.Close()
		return nil, err
	}
	d := &DB{DB: db, box: box, name: name, pin: pin, plain: plainPath}
	fail := func(err error) (*DB, error) {
		pin.Close()
		db.Close()
		return nil, err
	}
	data, err := box.Open(ctx)
	switch {
	case err == nil:
		if err := d.restore(ctx, data); err != nil {
			return fail(err)
		}
		d.last = sha256.Sum256(data)
	case errors.Is(err, ErrNotSealed):
		if plainPath != "" {
			if _, statErr := os.Stat(plainPath); statErr == nil {
				if err := d.adopt(ctx, plainPath); err != nil {
					return fail(fmt.Errorf("seal: moving %s in: %w", plainPath, err))
				}
			}
		}
	default:
		return fail(err)
	}
	return d, nil
}

// restore loads a serialized database into the shared memory one.
func (d *DB) restore(ctx context.Context, data []byte) error {
	tmp, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		return err
	}
	defer tmp.Close()
	c, err := tmp.Conn(ctx)
	if err != nil {
		return err
	}
	defer c.Close()
	if err := c.Raw(func(dc any) error { return dc.(deserializer).Deserialize(data) }); err != nil {
		return err
	}
	_, err = c.ExecContext(ctx, "VACUUM INTO 'file:"+d.name+"?vfs=memdb'")
	return err
}

// adopt copies an older plain database in, seals it, and removes the plain files.
func (d *DB) adopt(ctx context.Context, path string) error {
	src, err := sql.Open("sqlite", "file:"+path+"?mode=ro")
	if err != nil {
		return err
	}
	_, err = src.ExecContext(ctx, "VACUUM INTO 'file:"+d.name+"?vfs=memdb'")
	src.Close()
	if err != nil {
		return err
	}
	if err := d.Save(ctx); err != nil {
		return err
	}
	for _, p := range []string{path, path + "-wal", path + "-shm", path + "-journal"} {
		if err := os.Remove(p); err != nil && !errors.Is(err, os.ErrNotExist) {
			return err
		}
	}
	return nil
}

// Save seals the current contents if they changed since the last save.
func (d *DB) Save(ctx context.Context) error {
	d.mu.Lock()
	defer d.mu.Unlock()
	if d.pin == nil {
		return errors.New("seal: database closed")
	}
	// An immediate transaction keeps writers out while the bytes are copied, so the copy is consistent.
	if _, err := d.pin.ExecContext(ctx, "BEGIN IMMEDIATE"); err != nil {
		return err
	}
	var data []byte
	err := d.pin.Raw(func(dc any) error {
		var e error
		data, e = dc.(serializer).Serialize()
		return e
	})
	d.pin.ExecContext(ctx, "ROLLBACK")
	if err != nil {
		return err
	}
	if len(data) == 0 {
		return nil
	}
	sum := sha256.Sum256(data)
	if sum == d.last && d.box.Exists() {
		return nil
	}
	if err := d.box.Save(ctx, data); err != nil {
		return err
	}
	d.last = sum
	return nil
}

// Keep saves every interval until ctx ends. Errors are logged, not fatal: the next tick tries again.
func (d *DB) Keep(ctx context.Context, every time.Duration, l *log.Logger) {
	t := time.NewTicker(every)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			if err := d.Save(context.Background()); err != nil && l != nil && !strings.Contains(err.Error(), "closed") {
				l.Printf("seal: saving %s: %v", d.box.Path(), err)
			}
		}
	}
}

// Close saves a last time and closes the memory database (its contents are then gone from memory).
func (d *DB) Close(ctx context.Context) error {
	err := d.Save(ctx)
	d.mu.Lock()
	defer d.mu.Unlock()
	if d.pin != nil {
		d.pin.Close()
		d.pin = nil
	}
	d.DB.Close()
	return err
}

// Wipe closes without saving and deletes the sealed file and any plain one: the account's keys are gone.
func (d *DB) Wipe() error {
	d.mu.Lock()
	if d.pin != nil {
		d.pin.Close()
		d.pin = nil
	}
	d.DB.Close()
	d.mu.Unlock()
	err := d.box.Wipe()
	if d.plain != "" {
		for _, p := range []string{d.plain, d.plain + "-wal", d.plain + "-shm", d.plain + "-journal"} {
			if e := os.Remove(p); e != nil && !errors.Is(e, os.ErrNotExist) && err == nil {
				err = e
			}
		}
	}
	return err
}
