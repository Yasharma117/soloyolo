import { useState } from 'react'
import { SourceTooltip, type TouchPoint } from '../components/SourceTooltip/SourceTooltip'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'
import type { PromiseItem } from './types'

/** Lower-cases the first letter to sit mid-sentence, unless the first word is an acronym ("PAN card" stays). */
export const lowerFirst = (s: string) => (s.length > 1 && s[1] === s[1]!.toLowerCase() ? s[0]!.toLowerCase() + s.slice(1) : s)

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// Names that are also words a date or a sentence uses: "by May 5", "in June". Only replaced where they can't be the date.
const MONTHS = new Set(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])
const DATE_WORD = /\b(by|on|in|until|till|before|after|from|since|of|early|late|mid|end|next|last|this)\s+$/i

/**
 * The action with the person's name taken out, for sentences that already name them in the lead:
 * "Arjun asked you to send Arjun your link" reads "Arjun asked you to send them your link". "Arjun's" becomes "their".
 * Pass the whole name: "Arjun Mehta" goes as a whole before "Arjun" alone, so it never leaves "them Mehta".
 * Only the name as written counts (capitalised, or lower-cased at the very start, as `lowerFirst` leaves it), so a name that
 * is also a word ("may", "will") stays a word. A name next to a number ("May 5") or a month after "by", "in" and the
 * like ("by June") is a date, and stays as it is.
 */
export function withoutName(action: string, name: string): string {
  const full = name.trim().replace(/\s+/g, ' ')
  if (!full) return action
  const first = full.split(' ')[0]!
  const forms = full === first ? [first] : [full, first]
  // one pass, longest form first, so a full name kept as it is (next to a number) is never rescanned for its first name
  const alts = forms.flatMap((f) => [`^${escape(f[0]!.toLowerCase() + f.slice(1))}`, `\\b${escape(f)}`])
  const re = new RegExp(`(${alts.join('|')})(['’]s)?(?![\\w'’])`, 'g')
  return action.replace(re, (match, n: string, s: string | undefined, at: number, whole: string) => {
    const before = whole.slice(0, at)
    const after = whole.slice(at + match.length)
    if (/\d\s*$/.test(before) || /^\s*\d/.test(after)) return match
    if (MONTHS.has(first) && n.toLowerCase() === first.toLowerCase() && DATE_WORD.test(before)) return match
    return s ? 'their' : 'them'
  })
}

/** True when the lead (promiseLead) already says who: everything but "You said you'd". */
const leadNames = (item: Pick<PromiseItem, 'owner' | 'kind'>) => !(item.owner === 'me' && item.kind !== 'ask')

/** The action as the sentence says it: lower-cased, and without the person's name when the lead already has it. */
export function sayAction(item: Pick<PromiseItem, 'name' | 'owner' | 'kind' | 'action'>): string {
  const action = lowerFirst(item.action)
  return leadNames(item) ? withoutName(action, item.name) : action
}

/** The core of the product: who owes what, said as a sentence, the owed part underlined. */
function promiseLead(item: Pick<PromiseItem, 'name' | 'owner' | 'kind'>): string {
  const first = item.name.split(' ')[0]!
  if (item.owner === 'me') return item.kind === 'ask' ? `${first} asked you to ` : 'You said you’d '
  return item.kind === 'ask' ? `You asked ${first} to ` : `Waiting on ${first} to `
}

/** The whole sentence as plain words, for places that take a string (a sheet's subtitle). */
export function saySentence(item: Pick<PromiseItem, 'name' | 'owner' | 'kind' | 'action'>): string {
  return promiseLead(item) + sayAction(item)
}

/**
 * `showSource` makes the underlined phrase a link to where it came from: a tap shows the source quote in a tooltip
 * that grows from the finger. Off by default, because on cards and rows a tap on the sentence opens the person or
 * the snooze sheet, and flows rely on that; turn it on only where the sentence isn't itself the tap target.
 */
export function PromiseSentence({ item, size = 'large', struck, showSource }: { item: PromiseItem; size?: 'large' | 'small'; struck?: boolean; showSource?: boolean }) {
  const t = useTheme()
  const variant = size === 'large' ? 'sentence' : 'sentenceSmall'
  const [at, setAt] = useState<TouchPoint | null>(null)
  const quote = showSource && !struck ? item.source_text?.trim() : undefined
  return (
    <>
      <Text variant={variant} tone={struck ? 'tertiary' : 'primary'} style={struck && { textDecorationLine: 'line-through' }}>
        <Text variant={variant} tone={struck ? 'tertiary' : 'secondary'}>{promiseLead(item)}</Text>
        <Text variant={variant} tone={struck ? 'tertiary' : 'primary'}
              style={{ textDecorationLine: struck ? 'line-through' : 'underline', textDecorationColor: t.color.accent }}
              {...(quote ? { accessibilityRole: 'link' as const, accessibilityHint: 'Shows what they wrote',
                             onPress: (e: { nativeEvent: { pageX: number; pageY: number } }) => setAt({ x: e.nativeEvent.pageX, y: e.nativeEvent.pageY }) } : null)}>
          {sayAction(item)}
        </Text>
      </Text>
      {quote ? <SourceTooltip quote={quote} at={at} onClose={() => setAt(null)} /> : null}
    </>
  )
}
