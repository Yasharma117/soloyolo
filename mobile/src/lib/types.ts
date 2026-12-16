// The shapes `python -m spike serve` returns (spike/server.py). The demo returns the same.

export type Owner = 'me' | 'them'

export type Item = {
  person_id: number
  name: string
  networks?: string[]
  source_message_id: number
  /** The message in this person's chat that showed it was done, when the reader saw one (spike/store.py people). */
  done_message_id?: number | null
  owner: Owner
  kind: 'promise' | 'ask'
  action: string
  due: string | null
  status: 'open' | 'done'
  source_ts: number
  source_text: string | null
  resolved_by: string | null
  snoozed: boolean
  /** When a snooze ends, epoch seconds. Set only while snoozed. */
  snoozed_until?: number | null
  dismissed: boolean
  suggestion?: string | null
  /** With a suggestion that it repeats one this person closed lately (spike/settled.py): that item's source message. */
  suggestion_item?: number | null
  live?: boolean
  reasons?: string[]
  /** How many times you've snoozed it (an undone snooze doesn't count). Missing from an older soloyolo. */
  snooze_count?: number
  /** 'you': tracked by hand from a message; a re-read keeps it. */
  origin?: 'read' | 'you'
}

/** Your private note on a person (spike/server.py /api/note). Stays on the Mac; no model ever reads it. */
export type Note = { person_id: number; text: string; updated_at: number | null; expires_at: number | null }

export type TodaySummary = { today: Item[]; live: number; quiet: number; open: number }

export type PersonSummary = {
  id: number
  name: string
  score: number
  last: number
  networks: string[]
  muted?: boolean
  /** Messages in the chat. */
  count?: number
  commitments: Item[]
}

export type Person = PersonSummary & {
  handles: { network: string; address: string }[]
  attributes: { key: string; value: string; source: string }[]
  /** Words a muted chat is still read for ("₹", "rent"). Empty unless muted. */
  mute_keywords?: string[]
  /** Missing from a soloyolo older than the connections endpoint. */
  edges?: Edge[]
}

/** A connection between two people, with the line that says so (spike/server.py edges). */
export type Edge = { id: number; src: number; dst: number; src_name: string; dst_name: string; kind: string; note: string | null; quote: string | null; ts: number }

export type MergeWho = { id: number; name: string; networks: string[]; messages: number; detail: string | null }
/** Two chats that look like one person, and why soloyolo thinks so. */
export type MergePair = { a: MergeWho; b: MergeWho; score: number; reasons: string[] }

/** The last seven days: closed by you, closed without you, and open but quiet. */
export type Week = { since: number; done: Item[]; settled: Item[]; quiet: Item[] }

export type Message = { id: number; ts: number; from_me: number | boolean; text: string }

export type Status = {
  networks: { network: string; messages: number; last: number }[]
  groups: { source: string; lines: number; last: number }[]
  telegram: boolean
  last_read: number | null
  disclosures: string[]
  muted: { id: number; name: string }[]
}

export type Insight = {
  days: number
  closed: { by_you: number; by_signal: number }
  why: { off_chat: number; not_needed: number; let_go: number; misread: number }
}

export type Mark = 'done' | 'dismissed' | 'open' | 'snoozed' | 'clear'

export const isOpen = (c: Item) => c.status === 'open' && !c.snoozed && !c.dismissed
export const keyOf = (c: Item) => `${c.person_id}:${c.source_message_id}:${c.owner}`

export function ago(ts: number): string {
  const s = Date.now() / 1000 - ts
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))}m`
  if (s < 86400) return `${Math.round(s / 3600)}h`
  if (s < 86400 * 30) return `${Math.round(s / 86400)}d`
  return new Date(ts * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}

export const HOT = /^(due|overdue)|again|chased/i

/** A network's name as people write it. */
export const NETWORK_NAMES: Record<string, string> = { linkedin: 'LinkedIn', instagram: 'Instagram', x: 'X', whatsapp: 'WhatsApp' }

/** A file soloyolo found in Downloads, and how reading it is going (spike/setup.py). */
export type ImportJob = { file: string; network: string; state: 'reading' | 'saving' | 'done' | 'error'; found: string | null; summary: string | null; notes: string[]; error: string | null }
export type ExportFile = { file: string; network: string; size: number; modified: number; job: ImportJob | null }
export type SetupStatus = {
  /** connectord is built on the Mac. */
  ready: boolean
  whatsapp: { state: 'idle' | 'starting' | 'code' | 'linked' | 'error'; code: string | null; message: string | null; linked: boolean; syncing: boolean }
  /** Your own Telegram chats, read by connectord (not the morning-message bot). */
  telegram: { state: 'idle' | 'starting' | 'code' | 'password' | 'checking' | 'linked' | 'error'; hint: string | null; message: string | null; ready: boolean; linked: boolean }
  exports: ExportFile[]
  /** Chats with messages no pass has read yet. */
  unread: number
  /** Claude Code is installed on the Mac, so "Read with Claude" can work. */
  claude: boolean
  read: ReadPass
}
/** One pass over the chats that changed, which is what finds promises. Counts only: no names, no text. */
export type ReadPass = { state: 'idle' | 'reading' | 'done' | 'error'; extractor: 'claude-code' | 'heuristic' | null; total: number; done: number; failed: number; new: number; message: string | null
  /** Each chat as it was read, by id: the app names it. Missing from a soloyolo older than read progress. */
  chats?: ReadChat[]
  /** Keys (keyOf) of the items this pass found. */
  new_keys?: string[]
  /** Stop was pressed: the pass ends after the chat it's reading. */
  stopping?: boolean
  /** The pass ended early on Stop. */
  stopped?: boolean }
export type ReadChat = { person_id: number; new: number; failed: boolean }

/** The browser extension's sync, per network (spike/live.py). Times are epoch seconds, null until set. */
export type LiveNetwork = { enabled: boolean | null; ok: number | null; summary: string | null; you: string | null; error: string | null; failed: number | null }
export type LiveStatus = { paired: boolean; networks: Partial<Record<'linkedin' | 'instagram' | 'x', LiveNetwork>> }

/** /api/phone: whether soloyolo listens beyond this computer (serve --phone), where, and the phones paired with it. */
export type PhoneStatus = {
  on: boolean; url: string | null; how: 'tailscale' | 'lan' | 'given' | 'none' | null
  devices: { id: string; name: string; created: number; last_seen: number }[]
}
/** A one-time pairing code, its deep link and the QR code of that link (rows of '1' and '0'). */
export type PhoneCode = { code: string; url: string; link: string; expires_in: number; qr: string[] }
