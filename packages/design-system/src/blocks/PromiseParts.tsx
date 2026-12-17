import { LinearGradient } from 'expo-linear-gradient'
import { StyleSheet, View } from 'react-native'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'
import { byWhen } from './NudgeSheet'
import { sayAction } from './PromiseSentence'
import type { PromiseItem } from './types'

/** The part's number on a warm badge: 01, 02, 03. */
function Orb({ n }: { n: number }) {
  const t = useTheme()
  return (
    <View style={{ width: t.size.badge, height: t.size.badge, borderRadius: t.radius.pill, overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}>
      <LinearGradient colors={[t.color.warmFrom, t.color.warmTo]} style={StyleSheet.absoluteFill} />
      <Text variant="caption" style={{ color: t.color.onWarm }}>{`0${n}`}</Text>
    </View>
  )
}

/** One numbered part: the orb, the words, and the gradient line under them. */
function Part({ n, words, after }: { n: number; words: string; after?: string }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.xs, maxWidth: '100%' }}>
      <Orb n={n} />
      <View style={{ flexShrink: 1 }}>
        {/* punctuation sits inside the words, so a wrap never strands or floats a comma */}
        <Text variant="sentence">{words}{after ? <Text variant="sentence" tone="tertiary">{after}</Text> : null}</Text>
        {/* pulled up into the line's leading so the rule sits under the words, not under the line box */}
        <LinearGradient colors={[t.color.underlineFrom, t.color.underlineTo]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }}
                        style={{ height: t.stroke.thick, marginTop: -t.space.xxs, borderRadius: t.radius.pill }} />
      </View>
    </View>
  )
}

const Gap = ({ words }: { words: string }) => <Text variant="sentence" tone="tertiary">{words}</Text>

/**
 * A promise taken apart, as the Atoms redesign sets "I will (1) meditate for 5 mins, (2) when I wake up, so that I can
 * become (3) a mindful person": the connecting words quiet, the parts underlined and numbered in the order they're read.
 * The parts are what, when and who; "no date said" stands in for a missing date, so the gap is one you can see.
 */
export function PromiseParts({ item }: { item: PromiseItem }) {
  const t = useTheme()
  const first = item.name.split(' ')[0]!
  // "Arjun asked you to send Arjun the link": where the sentence already names them, the action says "them"
  const action = sayAction(item)
  // "send Rohan the scan ... for Rohan" says it twice: when the action names them, who is already in what
  const named = action.toLowerCase().includes(first.toLowerCase())
  const when = byWhen(item.due) ?? 'no date said'
  // the sentence in reading order, the gaps as strings; the parts get 01, 02, 03 as they come
  const words: (string | { words: string; after?: string })[] = item.owner === 'me'
    ? item.kind === 'ask'
      ? [{ words: first }, 'asked you to', { words: action, after: ',' }, { words: when }]
      : ['You said you’d', { words: action, after: ',' }, { words: when }, ...(named ? [] : ['for', { words: first }])]
    : [item.kind === 'ask' ? 'You asked' : 'Waiting on', { words: first }, 'to', { words: action, after: ',' }, { words: when }]
  let n = 0
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: t.space.xs, rowGap: t.space.sm }}>
      {words.map((w, i) => (typeof w === 'string' ? <Gap key={i} words={w} /> : <Part key={i} n={++n} words={w.words} after={w.after} />))}
    </View>
  )
}
