// One data layer for every screen. It talks to your soloyolo server (`python -m spike serve`) when it can
// reach it, and otherwise to the made-up demo, and says which.
//
// In a browser the app is served by soloyolo itself, so the server is wherever the page came from.
// On a phone it's the server you paired with (pair.tsx, docs/PHONE.md): its address and a device token, saved
// by connection.ts and sent as a Bearer token. Not paired yet, it tries EXPO_PUBLIC_SOLOYOLO_URL or
// 127.0.0.1:8765 (the iOS Simulator shares the Mac's network), so development works as before.
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { Platform } from 'react-native'
import * as connection from './connection'
import { demo } from './demo'
import { NotFound } from './errors'
import type { ReasonKey } from './reasons'
import type { Item, Mark, PhoneCode } from './types'

const here = typeof window !== 'undefined' && window.location?.origin?.startsWith('http') ? window.location.origin : null
const FALLBACK = (process.env.EXPO_PUBLIC_SOLOYOLO_URL ?? here ?? 'http://127.0.0.1:8765').replace(/\/$/, '')
/** A hosted soloyolo (docs/DEPLOY.md) that the pair screen offers first, when a build sets one. */
export const CLOUD_URL = process.env.EXPO_PUBLIC_SOLOYOLO_CLOUD_URL?.replace(/\/$/, '') || null

/** A cloud server asks each person to agree to its text before it signs a phone in. */
export type Consent = { version: string; text: string }
export class ConsentNeeded extends Error {
  constructor(readonly consent: Consent) {
    super('Read and agree to this first.')
  }
}

export type Mode = 'checking' | 'live' | 'demo'
/** Where this app is pointed. `lost`: the server no longer knows this phone (revoked), so it has to pair again. */
export type Connection = { url: string; paired: boolean; lost: boolean; demoChosen: boolean; loaded: boolean }

let mode: Mode = 'checking'
let version = 0
let token: string | null = null
let conn: Connection = { url: FALLBACK, paired: false, lost: false, demoChosen: false, loaded: false }
const listeners = new Set<() => void>()
const emit = () => listeners.forEach((l) => l())

const auth = (): Record<string, string> => (token ? { Authorization: `Bearer ${token}` } : {})

/** fetch that gives up after `ms`. Aborting alone isn't enough on Android: a request to an address nobody answers
 *  kept the Connect button spinning for 40 seconds past a 10-second abort, so the timer rejects on its own too. */
async function fetchWithin(url: string, init: RequestInit, ms: number): Promise<Response> {
  const ctl = new AbortController()
  let timer: ReturnType<typeof setTimeout> | undefined
  const late = new Promise<never>((_, reject) => {
    timer = setTimeout(() => { ctl.abort(); reject(new Error('timed out')) }, ms)
  })
  try {
    return await Promise.race([fetch(url, { ...init, signal: ctl.signal }), late])
  } finally {
    clearTimeout(timer)
  }
}

async function probe(): Promise<void> {
  try {
    const r = await fetchWithin(`${conn.url}/api/today`, { headers: auth() }, 2500)
    mode = r.ok && (r.headers.get('content-type') ?? '').includes('json') ? 'live' : 'demo'
    if (r.status === 401 && conn.paired) conn = { ...conn, lost: true }
  } catch {
    mode = 'demo'
  }
  emit()
}

async function start(): Promise<void> {
  const { saved, demo: demoChosen } = await connection.load()
  if (saved) token = saved.token
  conn = { url: saved?.url ?? FALLBACK, paired: !!saved, lost: false, demoChosen, loaded: true }
  emit() // screens waiting on `loaded` (Connect) can draw now, without waiting for a slow server to answer
  await probe()
}
let ready = start()

/** Trade a one-time code (from your computer, or an invite from a cloud server) for a device token, then use that
 * server from now on. A cloud server may first answer with its consent text: then call again with its version. */
export async function pair(url: string, code: string, consent?: string): Promise<void> {
  const cloud = url.startsWith('https://')
  let r: Response
  try {
    r = await fetchWithin(`${url}/api/phone/pair`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, name: Platform.OS === 'ios' ? 'iPhone' : 'Android phone', ...(consent ? { consent } : {}) }),
    }, 10000)
  } catch {
    throw new Error(cloud
      ? `Couldn’t reach soloyolo at ${url}. Check the address and your internet connection.`
      : `Couldn’t reach soloyolo at ${url}. Check it’s running with --phone and this phone is on the same Tailscale or Wi-Fi.`)
  }
  if (r.status === 412) {
    const body = (await r.json().catch(() => null)) as { consent?: Consent } | null
    if (body?.consent?.version && typeof body.consent.text === 'string') throw new ConsentNeeded(body.consent)
  }
  // 403 wrong code, 429 too many tries, 503 a cloud server not taking sign-ins yet: each says why in plain text.
  if (!r.ok) throw new Error([403, 429, 503].includes(r.status) ? await r.text()
    : cloud ? `soloyolo at ${url} answered ${r.status}.` : `soloyolo at ${url} answered ${r.status}. Is it started with --phone?`)
  const out = (await r.json()) as { token: string }
  await connection.save({ url, token: out.token })
  token = out.token
  conn = { url, paired: true, lost: false, demoChosen: false, loaded: true }
  mode = 'checking'
  ready = probe()
  await ready
  version++
  emit()
}

/** Forget the server this phone paired with. */
export async function disconnect(): Promise<void> {
  await connection.forget()
  token = null
  conn = { ...conn, url: FALLBACK, paired: false, lost: false }
  ready = probe()
  await ready
  version++
  emit()
}

/** Leaving Connect on first launch without connecting means "not now": remember the demo, so it isn't asked again
 *  this launch by every link that lands on Today. Does nothing once a choice is made or this phone is paired. */
export async function demoIfUndecided(): Promise<void> {
  if (!conn.paired && !conn.demoChosen) await chooseDemo()
}

/** Use the made-up demo, and stop asking to connect on launch. */
export async function chooseDemo(): Promise<void> {
  await connection.chooseDemo()
  conn = { ...conn, demoChosen: true }
  emit()
}

async function get<T>(path: string): Promise<T> {
  await ready
  if (mode !== 'live') return demo.get<T>(path)
  const r = await fetch(`${conn.url}${path}`, { headers: auth() })
  if (r.status === 404) throw new NotFound(await r.text())
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return (await r.json()) as T
}

async function post<T = unknown>(path: string, body: object): Promise<T> {
  const r = await fetch(`${conn.url}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', ...auth() }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(await r.text())
  return (await r.json()) as T
}

/** `reason` only after Not needed; `days` only for a snooze (1 to 60, default 3). */
export async function mark(c: Item, state: Mark, reason?: ReasonKey, days = 3): Promise<void> {
  await ready
  if (mode === 'live') {
    const body: Record<string, unknown> = { person_id: c.person_id, source_message_id: c.source_message_id, owner: c.owner, state }
    if (state === 'snoozed') body.days = days
    if (reason) body.reason = reason
    await post('/api/mark', body)
  } else {
    await demo.mark(c, reason === 'off_chat' ? 'done' : state)
  }
  version++
  emit()
}

export async function mute(personId: number, on: boolean): Promise<void> {
  await ready
  if (mode === 'live') await post('/api/mute', { person_id: personId, mute: on })
  else await demo.mute(personId, on)
  version++
  emit()
}

/** Your answer to "same person?". A yes returns the merge's id, which `undoMerge` takes back. */
export async function decideMerge(a: number, b: number, same: boolean): Promise<number | null> {
  await ready
  const id = mode === 'live' ? (await post<{ log_id?: number }>('/api/merge', { a, b, same })).log_id ?? null : await demo.merge(a, b, same)
  version++
  emit()
  return id
}

export async function undoMerge(logId: number): Promise<void> {
  await ready
  if (mode === 'live') await post('/api/merge/undo', { log_id: logId })
  else await demo.undoMerge(logId)
  version++
  emit()
}

/** Setting up from the app: ask WhatsApp for a pairing code, start syncing, or read an export from Downloads.
 *  Each returns at once; the progress is in /api/setup, which the screen reloads while something is running. */
/** The token to paste into the browser extension's options page. Made on the first ask. */
export async function liveToken(): Promise<string> {
  await ready
  const token = mode === 'live' ? (await post<{ token: string }>('/api/live/token', {})).token : demo.liveToken()
  version++
  emit()
  return token
}

/** A one-time code (and its QR) for pairing a phone. Only from the computer soloyolo runs on. */
export async function phoneCode(): Promise<PhoneCode> {
  await ready
  return post<PhoneCode>('/api/phone/code', {})
}

export async function revokePhone(id: string): Promise<void> {
  await post('/api/phone/revoke', { id })
  version++
  emit()
}

export async function setupAct(what: 'whatsapp' | 'sync' | 'import' | 'read' | 'telegram' | 'telegram-code', body: { phone?: string; file?: string; extractor?: string; code?: string } = {}): Promise<void> {
  await ready
  if (mode === 'live') await post(`/api/setup/${what}`, body)
  else demo.setup(what, body)
  version++
  emit()
}

/** The kill switch: soloyolo logs this device out of WhatsApp or Telegram and wipes its keys on the server. told is
 * false when the network couldn't be reached to log out (the keys are wiped anyway); note says where to check. */
export async function unlinkNetwork(network: 'whatsapp' | 'telegram'): Promise<{ told: boolean; note: string }> {
  await ready
  const r = mode === 'live' ? await post<{ told: boolean; note: string }>('/api/setup/unlink', { network }) : demo.unlink(network)
  version++
  emit()
  return r
}

export function refresh(): void {
  version++
  emit()
}

const subscribe = (l: () => void) => {
  listeners.add(l)
  return () => listeners.delete(l)
}

export function useMode(): Mode {
  return useSyncExternalStore(subscribe, () => mode)
}

export function useConnection(): Connection {
  return useSyncExternalStore(subscribe, () => conn)
}

/** Load a path; reloads after any mark, mute or refresh. */
export function useData<T>(path: string) {
  const v = useSyncExternalStore(subscribe, () => version)
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean; missing?: boolean }>({ data: null, error: null, loading: true })
  const load = useCallback(() => {
    let live = true
    get<T>(path)
      .then((data) => live && setState({ data, error: null, loading: false }))
      .catch((e: Error) => live && setState((s) => ({ ...s, error: e.message, loading: false, missing: e instanceof NotFound })))
    return () => { live = false }
  }, [path])
  useEffect(load, [load, v])
  return state
}

