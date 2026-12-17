// Made-up people, shaped like the real store, for when no soloyolo is reachable
// (Expo Go on a phone away from the Mac, or the web preview). Marks change it in memory.
import type { Edge, ImportJob, Insight, Item, LiveStatus, Mark, MergePair, Message, Note, Person, PersonSummary, SetupStatus, Status, TodaySummary, Week } from './types'
import { NotFound } from './errors'
import { isOpen, keyOf } from './types'

const now = () => Date.now() / 1000
const H = 3600
const D = 86400

type P = { id: number; name: string; networks: string[]; score: number; lastAgo: number; attrs: [string, string][]; muted?: boolean
  /** Words a muted chat is still read for. */
  mute_keywords?: string[]
  /** A whole WhatsApp number. The demo gives none: a made-up number could be a real stranger's, so the demo shows a
   *  masked one and Open chat stays off. */
  phone?: string }

let PEOPLE: P[] = [
  { id: 1, name: 'Rohan Mehta', networks: ['whatsapp'], score: 64, lastAgo: 3 * H, attrs: [['city', 'Gurugram']] },
  { id: 2, name: 'Ma', networks: ['whatsapp'], score: 120, lastAgo: 40 * 60, attrs: [] },
  { id: 3, name: 'Priya Nair', networks: ['linkedin', 'whatsapp'], score: 18, lastAgo: 26 * H, attrs: [['company', 'Northwind Labs'], ['position', 'Design Lead']] },
  { id: 4, name: 'Kabir Anand', networks: ['whatsapp', 'instagram'], score: 31, lastAgo: 2 * D, attrs: [] },
  { id: 5, name: 'Arjun Sethi', networks: ['linkedin'], score: 4, lastAgo: 6 * D, attrs: [['company', 'Quill'], ['position', 'Founder']] },
  { id: 6, name: 'Meera Iyer', networks: ['instagram'], score: 9, lastAgo: 4 * D, attrs: [] },
  { id: 7, name: 'Tanvi Rao', networks: ['x'], score: 3, lastAgo: 9 * D, attrs: [['x', '@tanvibuilds']] },
  { id: 8, name: 'Sector 72 flat owner', networks: ['whatsapp'], score: 6, lastAgo: 12 * D, attrs: [] },
  { id: 9, name: 'Nova (AI assistant)', networks: ['whatsapp'], score: 40, lastAgo: H, attrs: [], muted: true },
  // two chats that look like people above: the review queue at /merges
  { id: 10, name: 'Priya N', networks: ['instagram'], score: 2, lastAgo: 11 * D, attrs: [['company', 'Northwind Labs']] },
  { id: 11, name: 'Kabir trek', networks: ['x'], score: 1, lastAgo: 20 * D, attrs: [] },
]

let pairs: { a: number; b: number; score: number; reasons: string[] }[] = [
  { a: 3, b: 10, score: 0.86, reasons: ['Same first name and initial', 'Both linked to Northwind Labs'] },
  { a: 4, b: 11, score: 0.62, reasons: ['Same first name', 'Both linked to Weekend Trek'] },
]
const merged: { id: number; gone: P; pair: (typeof pairs)[number] }[] = []
// "Same person as...": pairs you picked, with what moved, so Undo can put it back
const picked: { id: number; kept: number; gone: P; moved: Item[]; dropped: typeof pairs; notes: [Note | undefined, Note | undefined] }[] = []
const MESSAGES: Record<number, number> = { 3: 312, 4: 890, 10: 14, 11: 6 }

const EDGES: Omit<Edge, 'src_name' | 'dst_name' | 'ts'>[] = [
  { id: 1, src: 3, dst: 5, kind: 'referred', note: 'forwarding your profile to Arjun at Quill', quote: 'Sent your profile to Arjun too, he runs Quill and is hiring designers' },
  { id: 2, src: 4, dst: 6, kind: 'knows', note: 'treks with Meera', quote: 'Meera bhi aa rahi hai trek pe, usse cafe list le lena' },
]

// what the last week closed, for /week: two by you, one by a bank SMS
const CLOSED: [number, 'me' | 'them', string, string, number, string][] = [
  [1, 'me', 'Send Rohan the broker’s number', 'Broker ka number bhej de', 5 * D, 'you'],
  [6, 'them', 'Send the Goa photos', 'photos kal bhejti hoon pakka', 6 * D, 'you'],
  [8, 'me', 'Pay ₹2,000 for the society maintenance', 'Maintenance 2000 this month', 4 * D, 'sms'],
]

let seq = 100
// Ma's electricity bill: asked, sent (MA_BILL_SENT), and asked again. The second ask carries the settled pass's
// suggestion (spike/settled.py), pointing at the first one.
const MA_BILL_SENT = 9602
// month first, as the app writes dates: "Dec 5"
const monthDay = (ts: number) => {
  const d = new Date(ts * 1000)
  return `${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()]} ${d.getDate()}`
}
function maBill(): Item[] {
  const sent = { ...it(2, 'me', 'Send Ma the electricity bill photo', 'Bijli ka bill aaya hai, photo bhej dena', 12 * D, false, [], 'ask'),
                 status: 'done' as const, done_message_id: MA_BILL_SENT }
  const again = it(2, 'me', 'Send Ma the electricity bill photo', 'Bijli ke bill ka photo bhej dena, wo log phir aaye the', 2 * D, false, ['2 days'], 'ask',
                   `You answered this on ${monthDay(now() - 11 * D)}`)
  return [{ ...again, suggestion_item: sent.source_message_id }, sent] // open first, as the server sorts them
}
// the message in Priya's chat where she sent the job description she promised (THREADS 3): done in the chat itself
const PRIYA_JD_SENT = 9601
function it(pid: number, owner: 'me' | 'them', action: string, src: string, agoS: number, live: boolean, reasons: string[],
            kind: 'promise' | 'ask' = 'promise', suggestion: string | null = null): Item {
  const p = PEOPLE.find((x) => x.id === pid)!
  return {
    person_id: pid, name: p.name, networks: p.networks, source_message_id: ++seq, owner, kind, action, due: null,
    status: 'open', source_ts: now() - agoS, source_text: src, resolved_by: null, snoozed: false, snoozed_until: null, dismissed: false, live, reasons, suggestion,
    done_message_id: null, snooze_count: 0,
  }
}

function fresh(): Item[] {
  seq = 100
  return [
    it(1, 'me', 'Send Rohan the rent agreement scan', 'Agreement ka scan bhej dena kal tak, broker maang raha hai', 2 * D, true, ['asked again 3h ago', 'due tomorrow']),
    it(2, 'me', 'Book Ma’s train ticket for the 21st', '21 ki ticket kara dena beta, Rajdhani mil jaye toh', D, true, ['said yesterday', 'close']),
    it(3, 'them', 'Share the hiring manager’s email', 'I’ll dig out Anand’s email and send it over this week', 3 * D, true, ['overdue 1d']),
    it(4, 'me', 'Return Kabir’s tripod', 'Tripod Sunday tak wapas kar dena', 9 * D, false, ['9 days'], 'promise',
       'In Weekend trek group, Kabir said “tripod mil gaya, thanks” 2 days ago'),
    it(5, 'me', 'Send Arjun your portfolio link', 'Would love to see your work, can you share a link?', 6 * D, false, ['6 days'], 'ask'),
    // snoozed once already, so a second snooze asks "Still on, or let it go?"
    { ...it(6, 'them', 'Send the list of cafes in Hauz Khas', 'will send you the list tonight!!', 4 * D, false, ['4 days']), snooze_count: 1 },
    it(7, 'me', 'Reply to Tanvi about the beta invite', 'any chance you could take a look at the beta this week?', 9 * D, false, ['9 days'], 'ask'),
    it(8, 'me', 'Pay ₹14,500 rent for November', 'Rent 14,500 by 5th please', 12 * D, false, ['12 days', 'money'], 'promise',
       'Bank SMS: ₹14,500 sent to landlord@ybl on Nov 4'),
    it(2, 'me', 'Call Mausi about the wedding dates', 'Mausi ko phone kar lena, dates confirm karni hai', 16 * D, false, ['16 days', 'close']),
    // closed in the chat itself: the reader saw the message that did it, so the row offers "Show me" (THREADS 3)
    { ...it(3, 'them', 'Send the job description', 'Will send you the JD tonight so you know what they want', 2 * D, false, []),
      status: 'done', done_message_id: PRIYA_JD_SENT },
    ...maBill(),
    // money in another currency counts as money too (spike/sms.py money_amounts), never converted
    it(7, 'them', 'Pay back $25 for the meetup tickets', 'I owe you $25 for the meetup tickets, will send it this week', 8 * D, false, ['8 days', 'money']),
  ]
}

// the store's due date, "2026-12-16", for a day this many days from today
const isoDay = (days: number) => {
  const d = new Date(Date.now() + days * D * 1000)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
// the demo's dated ones carry the date the way the store does, not only in their reasons ("due tomorrow", "overdue 1d")
const dated = (list: Item[]) => list.map((c) => (c.action.startsWith('Send Rohan') ? { ...c, due: 'tomorrow' }
  : c.action.startsWith('Share the hiring manager') ? { ...c, due: isoDay(-1) } : c))
let items = dated(fresh())
const original = new Map(items.map((c) => [c.source_message_id, { ...c }]))

let tracked = 700 // ids for items you track in the demo
// your private notes, by person: Rohan's shows what one looks like
const NOTES = new Map<number, Note>([[1, { person_id: 1, text: 'Moving flats in December. The broker is Sandeep, best called before 7 pm.',
                                           updated_at: now() - 5 * D, expires_at: null }]])

// [seconds ago, from me, text, and a fixed id for a message an item points at that isn't its source]
const THREADS: Record<number, [number, boolean, string, number?][]> = {
  1: [[3 * D, false, 'Bhai flat wale ne agreement maanga hai'], [2 * D, false, 'Agreement ka scan bhej dena kal tak, broker maang raha hai'],
      [2 * D - 600, true, 'haan bhejta hoon'], [5 * H, true, 'Will drop the society NOC at yours by Friday'], [3 * H, false, 'bhai scan??']],
  2: [[16 * D, false, 'Mausi ko phone kar lena, dates confirm karni hai'], [12 * D, false, 'Bijli ka bill aaya hai, photo bhej dena'],
      [11 * D, true, '[photo] ye lo', MA_BILL_SENT], [2 * D, false, 'Bijli ke bill ka photo bhej dena, wo log phir aaye the'],
      [2 * D - 120, false, '[voice note]'], [D + 400, false, 'Diwali ke baad aa rahe ho na?'],
      [D, false, '21 ki ticket kara dena beta, Rajdhani mil jaye toh'], [D - 300, true, 'ok ma, aaj dekhta hoon'], [40 * 60, false, '[call]']],
  3: [[4 * D, true, 'Hi Priya! Saw the Design Lead opening at Northwind, would love an intro to whoever is hiring'],
      [3 * D, false, 'Of course! I’ll dig out Anand’s email and send it over this week'], [3 * D - 900, true, 'Thank you so much 🙏'],
      [2 * D, false, 'Will send you the JD tonight so you know what they want'],
      [2 * D - 8 * H, false, 'Here’s the JD. The design system part is what they care about most', PRIYA_JD_SENT]],
}

// One chat read every 1.5 s: slow enough that Stop can land mid-pass on a slow emulator, quick enough to watch.
const DEMO_READ_SECS = 1.5

// Setting up in the demo: nothing is linked or read, it only walks through the states on a timer so the
// screens can be seen. The real thing is spike/setup.py.
const DEMO_EXPORT = 'Complete_LinkedInDataExport_11-02-2026.zip'
const DEMO_UNREAD = 9
// how the demo pass goes, chat by chat: [person, new items, failed]. 4 new in all; the flat owner's chat fails.
const DEMO_READ: [number, number, boolean][] = [[1, 1, false], [2, 2, false], [3, 0, false], [4, 1, false], [5, 0, false], [6, 0, false],
                                               [7, 0, false], [8, 0, true], [10, 0, false]]
const liveState = { paired: false }
const setupState: { wa: SetupStatus['whatsapp']; tg: SetupStatus['telegram'] & { at: number }; at: number; job: (ImportJob & { at: number }) | null; read: SetupStatus['read'] & { at: number; stopAt: number } } = {
  wa: { state: 'idle', code: null, message: null, linked: false, syncing: false }, at: 0, job: null,
  tg: { state: 'idle', hint: null, message: null, ready: true, linked: false, at: 0 },
  read: { state: 'idle', extractor: null, total: 0, done: 0, failed: 0, new: 0, message: null, at: 0, stopAt: 0, chats: [], new_keys: [] },
}
function setupNow(): SetupStatus {
  const s = setupState, t = now()
  if (s.wa.state === 'starting' && t - s.at > 1.5) s.wa = { ...s.wa, state: 'code', code: 'K7QM-2XPD' }
  if (s.wa.state === 'code' && t - s.at > 9) s.wa = { state: 'linked', code: null, message: null, linked: true, syncing: true }
  if (s.job && s.job.state === 'reading' && t - s.job.at > 2) Object.assign(s.job, { state: 'saving', found: '64 people', notes: ['messages.csv: 780 rows'] })
  if (s.job && s.job.state === 'saving' && t - s.job.at > 4.5)
    Object.assign(s.job, { state: 'done', summary: '312 new messages from 64 threads, 0 new group lines, 210 connections (640 new attributes)' })
  if (s.read.state === 'reading') {
    let done = Math.min(DEMO_UNREAD, Math.floor((t - s.read.at) / DEMO_READ_SECS))
    if (s.read.stopping) done = Math.min(done, s.read.stopAt) // Stop: the chat in hand finishes, no other starts
    const chats = DEMO_READ.slice(0, done).map(([person_id, n, failed]) => ({ person_id, new: n, failed }))
    const found = chats.reduce((a, c) => a + c.new, 0)
    const keys = chats.flatMap((c) => items.filter((x) => x.person_id === c.person_id && isOpen(x)).slice(0, c.new).map(keyOf))
    const over = done >= DEMO_UNREAD || (s.read.stopping && done >= s.read.stopAt)
    Object.assign(s.read, { total: over ? done : DEMO_UNREAD, done, failed: chats.filter((c) => c.failed).length, chats, new_keys: keys },
                  over ? { state: 'done', new: found, stopping: false, stopped: done < DEMO_UNREAD } : {})
  }
  if (s.tg.state === 'starting' && t - s.tg.at > 1.5) Object.assign(s.tg, { state: 'code', hint: 'sent to your Telegram app' })
  if (s.tg.state === 'checking' && t - s.tg.at > 1.5) Object.assign(s.tg, { state: 'linked', hint: null, linked: true })
  const { at: _tgAt, ...telegram } = s.tg
  return { ready: true, whatsapp: s.wa, telegram, exports: [{ file: DEMO_EXPORT, network: 'linkedin', size: 4_200_000, modified: t - 3600, job: s.job }],
           unread: s.read.state === 'done' ? DEMO_UNREAD - s.read.done : DEMO_UNREAD, claude: true, read: s.read }
}

const named = (id: number) => PEOPLE.find((p) => p.id === id)?.name
// a muted chat shows only what came from a message saying one of the words you kept (spike/store.py says_any)
const wordy = (ch: string | undefined) => !!ch && (/[0-9_]/.test(ch) || ch.toLowerCase() !== ch.toUpperCase())
const says = (text: string | null, words: string[]) => {
  const low = (text ?? '').toLowerCase()
  return words.some((w) => {
    const k = w.toLowerCase()
    for (let i = low.indexOf(k); i >= 0; i = low.indexOf(k, i + 1)) {
      if ((!wordy(k[0]) || !wordy(low[i - 1])) && (!wordy(k[k.length - 1]) || !wordy(low[i + k.length]))) return true
    }
    return false
  })
}
const visible = () => items.filter((c) => {
  const p = PEOPLE.find((x) => x.id === c.person_id)!
  return !p.muted || says(c.source_text, p.mute_keywords ?? [])
})

export const demo = {
  async get<T>(path: string): Promise<T> {
    const open = visible().filter(isOpen)
    if (path === '/api/today') {
      const live = open.filter((c) => c.live)
      return { today: live.slice(0, 3), live: live.length, quiet: open.length - live.length, open: open.length } satisfies TodaySummary as T
    }
    if (path === '/api/all') return [...open.filter((c) => c.live), ...open.filter((c) => !c.live)] as T
    if (path === '/api/people')
      return PEOPLE.map((p) => ({ id: p.id, name: p.name, score: p.score, last: now() - p.lastAgo, networks: p.networks, muted: !!p.muted,
                                  count: MESSAGES[p.id] ?? THREADS[p.id]?.length ?? 0,
                                  commitments: items.filter((c) => c.person_id === p.id) })) satisfies PersonSummary[] as T
    let m = path.match(/^\/api\/person\/([^/]+)$/)
    if (m) {
      const p = PEOPLE.find((x) => x.id === Number(m![1]))
      if (!p) throw new NotFound('No such person')
      return { id: p.id, name: p.name, score: p.score, last: now() - p.lastAgo, networks: p.networks, muted: !!p.muted,
               mute_keywords: p.muted ? p.mute_keywords ?? [] : [],
               handles: p.networks.map((n) => ({ network: n, address: n === 'whatsapp' ? p.phone ?? `+91 98xxx xx${40 + p.id}` : 'from export' })),
               attributes: p.attrs.map(([key, value]) => ({ key, value, source: 'demo' })),
               edges: EDGES.filter((e) => e.src === p.id || e.dst === p.id).filter((e) => named(e.src) && named(e.dst))
                 .map((e) => ({ ...e, src_name: named(e.src)!, dst_name: named(e.dst)!, ts: now() - 3 * D })),
               commitments: items.filter((c) => c.person_id === p.id) } satisfies Person as T
    }
    if (path === '/api/setup') return setupNow() as T
    if (path === '/api/live/status')
      return { paired: liveState.paired, networks: liveState.paired ? {
        linkedin: { enabled: true, ok: now() - 1200, summary: '12 new messages from 4 threads', you: 'You', error: null, failed: null },
        instagram: { enabled: false, ok: null, summary: null, you: null, error: null, failed: null },
        x: { enabled: false, ok: null, summary: null, you: null, error: null, failed: null },
      } : {} } satisfies LiveStatus as T
    if (path === '/api/merges') {
      const who = (id: number) => {
        const p = PEOPLE.find((x) => x.id === id)!
        return { id, name: p.name, networks: p.networks, messages: MESSAGES[id] ?? 0, detail: p.attrs[0]?.[1] ?? null }
      }
      return pairs.map((x) => ({ a: who(x.a), b: who(x.b), score: x.score, reasons: x.reasons })) satisfies MergePair[] as T
    }
    if (path === '/api/week') {
      const closed = CLOSED.map(([pid, owner, action, src, agoS, by], i): Item & { by: string } => ({
        person_id: pid, name: named(pid) ?? '', networks: PEOPLE.find((x) => x.id === pid)?.networks, source_message_id: 200 + i, owner, kind: 'promise',
        action, due: null, status: 'done', source_ts: now() - agoS, source_text: src, resolved_by: by, snoozed: false, dismissed: false, by }))
      const yours = visible().filter((c) => c.status === 'done' && c.resolved_by === 'you')
      return { since: now() - 7 * D, done: [...yours, ...closed.filter((c) => c.by === 'you')], settled: closed.filter((c) => c.by !== 'you'),
               quiet: open.filter((c) => !c.live) } satisfies Week as T
    }
    m = path.match(/^\/api\/thread\/(\d+)$/)
    if (m) {
      const mine = items.filter((c) => c.person_id === Number(m![1]))
      // a source quote can be part of the message ("Of course! I’ll dig out...")
      return (THREADS[Number(m[1])] ?? []).map(([a, me, text, fixed], i) => ({
        id: fixed ?? mine.find((c) => c.source_text && text.includes(c.source_text))?.source_message_id ?? 9000 + i, ts: now() - a, from_me: me, text,
      })) satisfies Message[] as T
    }
    m = path.match(/^\/api\/note\/(\d+)$/)
    if (m) return (NOTES.get(Number(m[1])) ?? { person_id: Number(m[1]), text: '', updated_at: null, expires_at: null }) satisfies Note as T
    if (path === '/api/insight')
      return { days: 30, closed: { by_you: 9, by_signal: 3 }, why: { off_chat: 6, not_needed: 2, let_go: 1, misread: 0 } } satisfies Insight as T
    if (path === '/api/status')
      return {
        networks: [{ network: 'whatsapp', messages: 5602, last: now() - 240 }, { network: 'linkedin', messages: 312, last: now() - 2 * D }],
        groups: [{ source: 'whatsapp-group', lines: 5403, last: now() - 600 }],
        telegram: true, last_read: now() - 18 * 60,
        disclosures: ['claude (claude code)', 'telegram (morning message)'],
        muted: PEOPLE.filter((p) => p.muted).map((p) => ({ id: p.id, name: p.name })),
      } satisfies Status as T
    throw new Error(`Not in the demo: ${path}`)
  },

  async mark(c: Item, state: Mark, days = 3): Promise<void> {
    const it = items.find((x) => x.source_message_id === c.source_message_id && x.owner === c.owner)
    if (!it) return
    if (state === 'clear') return void Object.assign(it, original.get(it.source_message_id))
    Object.assign(it, {
      suggestion: null, suggestion_item: null,
      resolved_by: 'you', status: state === 'done' ? 'done' : 'open', dismissed: state === 'dismissed', snoozed: state === 'snoozed',
      snoozed_until: state === 'snoozed' ? now() + days * D : null,
      snooze_count: (it.snooze_count ?? 0) + (state === 'snoozed' ? 1 : 0),
      live: state === 'open' ? true : it.live,
      reasons: state === 'open' && !it.reasons?.includes('you kept it on') ? ['you kept it on', ...(it.reasons ?? [])] : it.reasons,
    })
  },

  /** Track a message from a demo thread, as the server's POST /api/item does. */
  async track(personId: number, messageId: number, owner: Item['owner'], action: string, kind: Item['kind']): Promise<Item> {
    const p = PEOPLE.find((x) => x.id === personId)
    const msg = (await this.get<Message[]>(`/api/thread/${personId}`)).find((x) => x.id === messageId)
    const said = action.replace(/\s+/g, ' ').trim()
    if (!p || !msg) throw new Error('no such message')
    if (!said || said.length > 200) throw new Error('bad request')
    if (items.some((c) => c.person_id === p.id && c.owner === owner && (c.source_message_id === messageId || c.source_text === msg.text)))
      throw new Error('already tracked')
    const src = ++tracked // an id no other demo message has; the thread finds it by its text
    const added: Item = {
      person_id: p.id, name: p.name, networks: p.networks, source_message_id: src, owner, kind, action: said, due: null, status: 'open',
      source_ts: msg.ts, source_text: msg.text, resolved_by: null, snoozed: false, snoozed_until: null, dismissed: false,
      live: now() - msg.ts < 3 * D, reasons: [], suggestion: null, done_message_id: null, snooze_count: 0, origin: 'you',
    }
    items = [...items, added]
    original.set(src, { ...added })
    return added
  },

  /** Your private note, kept in memory like the demo's marks. */
  note(personId: number, text: string, expiresAt: number | null): Note {
    const trimmed = text.trim()
    if (!trimmed) {
      NOTES.delete(personId)
      return { person_id: personId, text: '', updated_at: null, expires_at: null }
    }
    const n = { person_id: personId, text: trimmed, updated_at: now(), expires_at: expiresAt }
    NOTES.set(personId, n)
    return n
  },

  liveToken(): string {
    liveState.paired = true // in the demo, showing the token stands in for pasting it into the extension
    return 'demo-3f9a1c7e2b'
  },

  setup(what: 'whatsapp' | 'sync' | 'import' | 'read' | 'telegram' | 'telegram-code', body: { phone?: string; file?: string; extractor?: string; code?: string }): void {
    if (what === 'whatsapp') {
      if (!/^\d{8,15}$/.test((body.phone ?? '').replace(/[\s+()-]/g, ''))) throw new Error('Enter your number with the country code, digits only, like 919800000000.')
      Object.assign(setupState, { wa: { state: 'starting', code: null, message: null, linked: false, syncing: false }, at: now() })
    } else if (what === 'import') {
      setupState.job = { file: DEMO_EXPORT, network: 'linkedin', state: 'reading', found: null, summary: null, notes: [], error: null, at: now() }
    } else if (what === 'telegram') {
      if (!/^\d{8,15}$/.test((body.phone ?? '').replace(/[\s+()-]/g, ''))) throw new Error('Enter your number with the country code, digits only, like 919800000000.')
      Object.assign(setupState.tg, { state: 'starting', hint: null, message: null, at: now() })
    } else if (what === 'telegram-code') {
      Object.assign(setupState.tg, { state: 'checking', at: now() })
    } else if (what === 'read') {
      setupState.read = { state: 'reading', extractor: body.extractor === 'heuristic' ? 'heuristic' : 'claude-code', total: 0, done: 0, failed: 0, new: 0, message: null, at: now(),
                          stopAt: 0, chats: [], new_keys: [], stopping: false, stopped: false }
    }
  },

  /** Same: the smaller chat folds into the bigger one. Different: the pair is never asked again. */
  async merge(a: number, b: number, same: boolean): Promise<number | null> {
    const pair = pairs.find((x) => (x.a === a && x.b === b) || (x.a === b && x.b === a))
    if (!pair) throw new Error('No such suggestion')
    pairs = pairs.filter((x) => x !== pair)
    if (!same) return null
    const gone = PEOPLE.find((p) => p.id === pair.b)!
    PEOPLE = PEOPLE.filter((p) => p !== gone)
    merged.push({ id: merged.length + 1, gone, pair })
    return merged.length
  },

  /** "Same person as...": the chat with fewer messages folds into the other, its promises with it. */
  async mergeWith(a: number, b: number): Promise<{ logId: number; kept: number }> {
    const pa = PEOPLE.find((p) => p.id === a), pb = PEOPLE.find((p) => p.id === b)
    if (!pa || !pb || a === b) throw new Error('No such person')
    const size = (p: P) => MESSAGES[p.id] ?? p.score
    const [kept, gone] = size(pb) > size(pa) ? [pb, pa] : [pa, pb]
    const dropped = pairs.filter((x) => x.a === gone.id || x.b === gone.id)
    pairs = pairs.filter((x) => !dropped.includes(x))
    const moved = items.filter((c) => c.person_id === gone.id)
    moved.forEach((c) => Object.assign(c, { person_id: kept.id, name: kept.name }))
    PEOPLE = PEOPLE.filter((p) => p !== gone)
    // a private note moves with the chat, onto the end of the kept one's, as identity.py's merge does
    const notes: [Note | undefined, Note | undefined] = [NOTES.get(kept.id), NOTES.get(gone.id)]
    const [nk, ng] = notes
    if (ng) {
      NOTES.delete(gone.id)
      NOTES.set(kept.id, nk ? { person_id: kept.id, text: `${nk.text}\n\n${ng.text}`, updated_at: Math.max(nk.updated_at ?? 0, ng.updated_at ?? 0),
                               expires_at: nk.expires_at === null || ng.expires_at === null ? null : Math.max(nk.expires_at, ng.expires_at) }
                            : { ...ng, person_id: kept.id })
    }
    picked.push({ id: 1000 + picked.length, kept: kept.id, gone, moved, dropped, notes })
    return { logId: 1000 + picked.length - 1, kept: kept.id }
  },

  async undoMerge(id: number): Promise<void> {
    const pk = picked.find((x) => x.id === id)
    if (pk && !PEOPLE.includes(pk.gone)) {
      PEOPLE = [...PEOPLE, pk.gone]
      pk.moved.forEach((c) => Object.assign(c, { person_id: pk.gone.id, name: pk.gone.name }))
      const [nk, ng] = pk.notes // both notes back as they were
      if (ng) {
        if (nk) NOTES.set(pk.kept, nk)
        else NOTES.delete(pk.kept)
        NOTES.set(pk.gone.id, ng)
      }
      // a merge you took back is a no: that pair isn't asked about again, the others are
      pairs = [...pairs, ...pk.dropped.filter((x) => ![x.a, x.b].includes(pk.kept))]
      return
    }
    const m = merged.find((x) => x.id === id)
    if (m && !PEOPLE.includes(m.gone)) PEOPLE = [...PEOPLE, m.gone] // split apart again, and not asked again
  },

  async mute(personId: number, on: boolean, keywords?: string[]): Promise<void> {
    const p = PEOPLE.find((x) => x.id === personId)
    if (p) Object.assign(p, { muted: on, mute_keywords: on ? keywords ?? [] : [] })
  },

  stopRead(): void {
    const r = setupState.read
    if (r.state !== 'reading' || r.stopping) return
    Object.assign(r, { stopping: true, stopAt: Math.min(DEMO_UNREAD, Math.floor((now() - r.at) / DEMO_READ_SECS) + 1) })
  },
}
