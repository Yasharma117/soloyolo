// Package protocol is SCP/1, the soloyolo connector protocol (docs/PROTOCOL.md): how a connector hands the
// events its adapters see to a hub that keeps each person's store. The client side is internal/relay; the hub
// is hub.go.
package protocol

import (
	"encoding/json"
	"time"

	"github.com/yasharma117/soloyolo/connectord/internal/adapter"
)

// Version is the protocol version this code speaks.
const Version = 1

// Header carries the version on every request, so the hub can refuse before reading the body.
const Header = "Soloyolo-Protocol"

const (
	MaxBytes = 8 << 20 // a request body
	MaxBatch = 500     // events in one batch
)

// Paths, all POST.
const (
	PathHello  = "/v1/connector/hello"
	PathEvents = "/v1/connector/events"
	PathStatus = "/v1/connector/status"
)

// Connector says what is talking, for the operator's status page. Free text, never trusted.
type Connector struct {
	Name     string `json:"name"`
	Version  string `json:"version"`
	Platform string `json:"platform"`
}

// Account is one linked account a connector runs.
type Account struct {
	ID         string `json:"id"`
	Network    string `json:"network"`
	RemoteUser string `json:"remote_user,omitempty"`
}

type Hello struct {
	Protocol  int       `json:"protocol"`
	Connector Connector `json:"connector"`
	Accounts  []Account `json:"accounts"`
}

type HelloReply struct {
	Protocol int    `json:"protocol"`
	Person   string `json:"person"`
	MaxBatch int    `json:"max_batch"`
	MaxBytes int    `json:"max_bytes"`
}

// Envelope is one event and the account that saw it.
type Envelope struct {
	Account string        `json:"account"`
	Event   adapter.Event `json:"event"`
}

type Batch struct {
	Protocol int               `json:"protocol"`
	Seq      int64             `json:"seq"`
	Events   []json.RawMessage `json:"events"`
}

type Ack struct {
	Acked      int64 `json:"acked"`
	Stored     int   `json:"stored"`
	Duplicates int   `json:"duplicates"`
	Ignored    int   `json:"ignored"`
}

type Status struct {
	Protocol int       `json:"protocol"`
	Account  string    `json:"account"`
	State    string    `json:"state"` // connected | syncing | logged_out | error
	Error    string    `json:"error,omitempty"`
	History  int       `json:"history,omitempty"`
	Time     time.Time `json:"time"`
}

// Error is every non-2xx body. Index, on a 422, is the batch position of the event that failed.
type Error struct {
	Error     string `json:"error"`
	Index     *int   `json:"index,omitempty"`
	Supported []int  `json:"supported,omitempty"`
}

// Kinds is the closed set of event kinds in version 1.
var Kinds = map[adapter.EventKind]bool{
	adapter.EventMessage: true, adapter.EventEdit: true, adapter.EventReaction: true, adapter.EventRead: true,
	adapter.EventLogout: true, adapter.EventCall: true, adapter.EventContact: true,
}

// States is the closed set of account states.
var States = map[string]bool{"connected": true, "syncing": true, "logged_out": true, "error": true}
