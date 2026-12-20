// Turns /api/insight's numbers into the one thing worth saying. The server counts over its last `days` (30); the
// words live here. Nothing is said until there's enough to say it honestly: five closed and three reasons at least.
import type { Insight } from './types'

/** `eyebrow` names the span the numbers cover, so the label under it says what they're about, not when. */
export type Said = { eyebrow: string; label: string; headline: string; body: string }

export function sayInsight(i: Insight | null | undefined): Said | null {
  if (!i) return null
  const closed = i.closed.by_you + i.closed.by_signal
  const answered = i.why.off_chat + i.why.not_needed + i.why.let_go + i.why.misread
  if (closed < 5) return null
  const eyebrow = `The last ${i.days} days`
  if (answered >= 3 && i.why.off_chat * 2 >= answered)
    return { eyebrow, label: 'What closes your promises', headline: 'Most close off the chat',
             body: `${i.why.off_chat} of the ${answered} you gave a reason for were done somewhere soloyolo can’t read. That’s why quiet ones count as done.` }
  if (answered >= 3 && i.why.misread * 3 >= answered)
    return { eyebrow, label: 'How soloyolo is reading', headline: 'Some weren’t promises',
             body: `${i.why.misread} of the ${answered} you dismissed were never real promises. Each one you mark teaches the next read.` }
  if (i.closed.by_signal >= 2)
    return { eyebrow, label: 'How they closed', headline: 'Closed without asking you',
             body: `${i.closed.by_signal} settled from a bank SMS or a group chat, and you confirmed each. You closed ${i.closed.by_you} yourself.` }
  return { eyebrow, label: 'What you kept', headline: `${closed} kept`, body: 'Everything you said you’d do and did, counted whether or not the chat said so.' }
}
