import { formatDate } from '../format'

/** What a block needs to draw a promise. The app's own item type is a superset of this. */
export type PromiseItem = {
  name: string
  owner: 'me' | 'them'
  kind: 'promise' | 'ask'
  action: string
  source_text?: string | null
  source_ts: number
  networks?: string[]
  reasons?: string[]
  due?: string | null
  /** What a bank SMS or a group chat says about it being settled. Shown, never acted on without you. */
  suggestion?: string | null
  /** When a snooze ends, epoch seconds: a snoozed row says when it comes back. */
  snoozed_until?: number | null
}

/** Time since, short, for the right edge of a row or a card header: "4m", "3h", "2d"; a date ("Dec 3") after a week. */
export function ago(ts: number, now = Date.now() / 1000): string {
  const s = now - ts
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))}m`
  if (s < 86400) return `${Math.round(s / 3600)}h`
  if (s < 86400 * 7) return `${Math.round(s / 86400)}d`
  return formatDate(ts, now)
}

/** The same inside a sentence or caption: "2d ago", or "Dec 3" after a week (a date doesn't take "ago"). */
export function agoText(ts: number, now = Date.now() / 1000): string {
  return now - ts < 86400 * 7 ? `${ago(ts, now)} ago` : ago(ts, now)
}
