import type { TextStyle } from 'react-native'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'
import type { PromiseItem } from './types'

const lower = (s: string) => (s.length > 1 && s[1] === s[1]!.toLowerCase() ? s[0]!.toLowerCase() + s.slice(1) : s)

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/**
 * The action with the person's own name taken out, for sentences that already name them in the lead:
 * "Arjun asked you to send Arjun your link" reads "Arjun asked you to send them your link". "Arjun's" becomes "their".
 */
export function withoutName(action: string, first: string): string {
  if (!first) return action
  return action.replace(new RegExp(`\\b${escape(first)}(['’]s)?\\b`, 'gi'), (_, s?: string) => (s ? 'their' : 'them'))
}

/** True when the lead (promiseLead) already says who: everything but "You said you'd". */
export const leadNames = (item: Pick<PromiseItem, 'owner' | 'kind'>) => !(item.owner === 'me' && item.kind !== 'ask')

/** The action as the sentence says it: lower-cased, and without the person's name when the lead already has it. */
export function sayAction(item: Pick<PromiseItem, 'name' | 'owner' | 'kind' | 'action'>): string {
  const action = lower(item.action)
  return leadNames(item) ? withoutName(action, item.name.split(' ')[0]!) : action
}

/** The core of the product: who owes what, said as a sentence, the owed part underlined. */
export function promiseLead(item: Pick<PromiseItem, 'name' | 'owner' | 'kind'>): string {
  const first = item.name.split(' ')[0]!
  if (item.owner === 'me') return item.kind === 'ask' ? `${first} asked you to ` : 'You said you’d '
  return item.kind === 'ask' ? `You asked ${first} to ` : `Waiting on ${first} to `
}

export function PromiseSentence({ item, size = 'large', struck, style }: { item: PromiseItem; size?: 'large' | 'small'; struck?: boolean; style?: TextStyle }) {
  const t = useTheme()
  return (
    <Text variant={size === 'large' ? 'sentence' : 'sentenceSmall'} tone={struck ? 'tertiary' : 'primary'}
          style={[struck && { textDecorationLine: 'line-through' }, style]}>
      <Text variant={size === 'large' ? 'sentence' : 'sentenceSmall'} tone={struck ? 'tertiary' : 'secondary'}>{promiseLead(item)}</Text>
      <Text variant={size === 'large' ? 'sentence' : 'sentenceSmall'} tone={struck ? 'tertiary' : 'primary'}
            style={{ textDecorationLine: struck ? 'line-through' : 'underline', textDecorationColor: t.color.accent }}>{sayAction(item)}</Text>
    </Text>
  )
}
