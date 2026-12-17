// One way to show numbers, money and time everywhere, dates month first (UX writing: "Apr 11, 2025", "Thu, Dec 18", "2 hours ago"
// under a day, "1.2K"). Screens never format by hand.

const locale = 'en-IN'

export function formatINR(amount: number): string {
  return new Intl.NumberFormat(locale, { style: 'currency', currency: 'INR', maximumFractionDigits: amount % 1 ? 2 : 0 }).format(amount)
}

export function formatCount(n: number): string {
  return n.toLocaleString(locale)
}

/** "1 chat", "1,204 chats"; pass `many` when adding an s isn't right: plural(n, 'chat has', 'chats have'). */
export function plural(n: number, one: string, many = `${one}s`): string {
  return `${formatCount(n)} ${n === 1 ? one : many}`
}

/** 1.2K, 15.4M. */
export function formatCompact(n: number): string {
  if (n < 1000) return String(n)
  const [d, s] = n < 1e6 ? [1e3, 'K'] : n < 1e9 ? [1e6, 'M'] : [1e9, 'B']
  const v = n / d
  return `${v >= 100 ? Math.round(v) : Math.round(v * 10) / 10}${s}`
}

/** "Apr 11, 2025", or "Apr 11" this year. */
export function formatDate(ts: number, now = Date.now() / 1000): string {
  const d = new Date(ts * 1000), y = new Date(now * 1000).getFullYear()
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', ...(d.getFullYear() !== y && { year: 'numeric' }) })
}

/** "4 min ago", "2 hours ago" under a day; the date after that. */
export function formatRelative(ts: number, now = Date.now() / 1000): string {
  const s = Math.max(0, now - ts)
  if (s < 60) return 'now'
  if (s < 3600) return `${Math.round(s / 60)} min ago`
  if (s < 86400) { const h = Math.round(s / 3600); return `${h} ${h === 1 ? 'hour' : 'hours'} ago` }
  return formatDate(ts, now)
}

/** A day with its weekday, month first: "Thu, Dec 18". The year only when it's half a year or more away, where the
 *  weekday and day alone could be another year's ("Thu, Jan 15, 2027"); a snooze into January needs none. */
export function formatDay(ts: number, now = Date.now() / 1000): string {
  const far = Math.abs(ts - now) > 182 * 86400
  return new Date(ts * 1000).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', ...(far && { year: 'numeric' }) })
}

/** A due date as the store keeps it ("2026-12-18") read as words: "today", "tomorrow", else "Dec 18". A due that's
 *  already words ("tomorrow", "Friday", as the demo writes it) passes through. */
export function formatDue(due: string, now = Date.now() / 1000): string {
  const iso = due.trim().match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!iso) return due.trim()
  const at = new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]))
  const n = new Date(now * 1000)
  const days = Math.round((at.getTime() - new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime()) / 86400e3)
  return days === 0 ? 'today' : days === 1 ? 'tomorrow' : formatDate(at.getTime() / 1000, now)
}

/** When a snoozed promise comes back, by the calendar: "back today", "back tomorrow", else "back Thu, Dec 18". */
export function formatBack(ts: number, now = Date.now() / 1000): string {
  const d = new Date(ts * 1000), n = new Date(now * 1000)
  const days = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
    - new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime()) / 86400e3)
  if (days <= 0) return 'back today'
  if (days === 1) return 'back tomorrow'
  return `back ${formatDay(ts, now)}`
}
