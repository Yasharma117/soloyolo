// Package relay runs connectord as a connector for a hub (docs/PROTOCOL.md): the adapters log in and
// listen as usual, but events go to the hub over SCP/1 instead of into a local message store.
//
// Its local state is only what a connector needs: the accounts, the ids it has already seen (so a message
// that arrives live and again in history sync is sent once), and an outbox of events the hub hasn't acked.
// Message text sits in the outbox until the hub acks it, then it's deleted.
package relay

import (
	"context"
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"encoding/json"
	"fmt"

	_ "modernc.org/sqlite"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
	"github.com/yasharma117/soloyolo/connectord/internal/protocol"
	"github.com/yasharma117/soloyolo/connectord/internal/store"
)

const schema = `
CREATE TABLE IF NOT EXISTS account (
  id TEXT PRIMARY KEY,
  network TEXT NOT NULL,
  remote_user TEXT,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
-- Hash of (network, remote_id): enough to dedupe, and says nothing about the message.
CREATE TABLE IF NOT EXISTS seen (key TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS outbox (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  body TEXT NOT NULL,          -- one protocol.Envelope as JSON
  size INTEGER NOT NULL
);`

// Store is the relay's local state. It satisfies daemon.Store.
type Store struct {
	db *sql.DB
	// Wake, when set, is poked (without blocking) after an event is queued, so the sender goes at once.
	Wake chan struct{}
}

func Open(path string) (*Store, error) {
	db, err := sql.Open("sqlite", "file:"+path+"?_pragma=journal_mode(WAL)&_pragma=busy_timeout(5000)")
	if err != nil {
		return nil, err
	}
	db.SetMaxOpenConns(1)
	if _, err := db.Exec(schema); err != nil {
		db.Close()
		return nil, fmt.Errorf("relay schema: %w", err)
	}
	return &Store{db: db, Wake: make(chan struct{}, 1)}, nil
}

func (s *Store) Close() error { return s.db.Close() }

func (s *Store) PutAccount(ctx context.Context, a store.Account) error {
	_, err := s.db.ExecContext(ctx,
		`INSERT INTO account(id, network, remote_user) VALUES (?, ?, NULLIF(?, ''))
		 ON CONFLICT(id) DO UPDATE SET remote_user = COALESCE(NULLIF(excluded.remote_user, ''), remote_user)`,
		a.ID, a.Network, a.RemoteUser)
	return err
}

// DeleteAccount forgets an account (after it was logged out). Messages already stored stay.
func (s *Store) DeleteAccount(ctx context.Context, id string) error {
	_, err := s.db.ExecContext(ctx, `DELETE FROM account WHERE id = ?`, id)
	return err
}

func (s *Store) Accounts(ctx context.Context) ([]store.Account, error) {
	rows, err := s.db.QueryContext(ctx, `SELECT id, network, COALESCE(remote_user, '') FROM account ORDER BY created_at, id`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	out := []store.Account{}
	for rows.Next() {
		var a store.Account
		if err := rows.Scan(&a.ID, &a.Network, &a.RemoteUser); err != nil {
			return nil, err
		}
		out = append(out, a)
	}
	return out, rows.Err()
}

// AddEvent queues an event for the hub. It reports whether it was new: an event with a remote id that was
// queued before is dropped here. Contact events have no remote id and always go (the hub only ever improves a
// name with them).
func (s *Store) AddEvent(ctx context.Context, e adapter.Event) (bool, error) {
	return s.Enqueue(ctx, "", e)
}

// Enqueue is AddEvent with the account that saw the event.
func (s *Store) Enqueue(ctx context.Context, account string, e adapter.Event) (bool, error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return false, err
	}
	defer tx.Rollback()
	isNew := true
	if e.RemoteID != "" {
		sum := sha256.Sum256([]byte(e.Network + "\x00" + e.RemoteID))
		res, err := tx.ExecContext(ctx, `INSERT OR IGNORE INTO seen(key) VALUES (?)`, hex.EncodeToString(sum[:16]))
		if err != nil {
			return false, err
		}
		n, _ := res.RowsAffected()
		isNew = n == 1
	}
	if !isNew {
		return false, nil
	}
	body, err := json.Marshal(protocol.Envelope{Account: account, Event: e})
	if err != nil {
		return false, err
	}
	if _, err := tx.ExecContext(ctx, `INSERT INTO outbox(body, size) VALUES (?, ?)`, string(body), len(body)); err != nil {
		return false, err
	}
	if err := tx.Commit(); err != nil {
		return false, err
	}
	select {
	case s.Wake <- struct{}{}:
	default:
	}
	// A contact event isn't a "new message" for the daemon's notifications.
	return e.Kind != adapter.EventContact, nil
}

// Item is one queued envelope and its place in the outbox.
type Item struct {
	Seq  int64
	Body json.RawMessage
}

// Pending returns up to max queued envelopes, and at most maxBytes of them (but always at least one), oldest
// first.
func (s *Store) Pending(ctx context.Context, max, maxBytes int) ([]Item, error) {
	rows, err := s.db.QueryContext(ctx, `SELECT seq, body, size FROM outbox ORDER BY seq LIMIT ?`, max)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []Item
	total := 0
	for rows.Next() {
		var it Item
		var body string
		var size int
		if err := rows.Scan(&it.Seq, &body, &size); err != nil {
			return nil, err
		}
		if len(out) > 0 && total+size > maxBytes {
			break
		}
		it.Body = json.RawMessage(body)
		out, total = append(out, it), total+size
	}
	return out, rows.Err()
}

// Ack deletes everything queued up to and including seq: the hub has it.
func (s *Store) Ack(ctx context.Context, seq int64) error {
	_, err := s.db.ExecContext(ctx, `DELETE FROM outbox WHERE seq <= ?`, seq)
	return err
}

// Drop deletes one queued envelope that the hub refused as invalid, so it doesn't block the rest.
func (s *Store) Drop(ctx context.Context, seq int64) error {
	_, err := s.db.ExecContext(ctx, `DELETE FROM outbox WHERE seq = ?`, seq)
	return err
}

// Queued is how many events wait for the hub.
func (s *Store) Queued(ctx context.Context) (n int, err error) {
	err = s.db.QueryRowContext(ctx, `SELECT COUNT(*) FROM outbox`).Scan(&n)
	return
}
