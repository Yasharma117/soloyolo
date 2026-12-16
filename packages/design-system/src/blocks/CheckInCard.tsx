import { View } from 'react-native'
import Animated, { useReducedMotion, withTiming, type EntryAnimationsValues } from 'react-native-reanimated'
import { Button } from '../components/Button/Button'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { Press } from '../motion'
import { useTheme } from '../theme'
import { withoutName } from './PromiseSentence'
import { ago, type PromiseItem } from './types'

const lower = (s: string) => (s.length > 1 && s[1] === s[1]!.toLowerCase() ? s[0]!.toLowerCase() + s.slice(1) : s)

// The next card rises into place. Only position moves, never opacity: on an Android with animations off a layout
// animation can stop at its first frame, and a fade that stops there would leave the card blank.
const rise = (ms: number, by: number) => (values: EntryAnimationsValues) => {
  'worklet'
  void values
  return { initialValues: { transform: [{ translateY: by }] }, animations: { transform: [{ translateY: withTiming(0, { duration: ms }) }] } }
}

export type CheckInAction = { label: string; onPress: () => void }

/**
 * One quiet promise, asked about plainly: "Is <it> still on?" (from the Atoms redesign's check-in, "Is Read 10 pages
 * still working for you?"). An eyebrow, the question with the promise picked out, two facts side by side, one warm
 * action and one soft one. When more are waiting, cards stack behind it, so the pile reads at a glance.
 *
 * soloyolo assumes quiet things are done; this is the calm way to catch the one that isn't.
 */
export function CheckInCard({ item, waiting = 0, yes, no, onSkip }: {
  item: PromiseItem
  /** How many more are behind this one: draws up to two cards in the stack. */
  waiting?: number
  /** The warm action: "Still on". */
  yes: CheckInAction
  /** The soft action: "It's done". */
  no: CheckInAction
  onSkip?: () => void
}) {
  const t = useTheme()
  const first = item.name.split(' ')[0]!
  const card = { backgroundColor: t.color.surface, borderRadius: t.radius.card, borderWidth: t.stroke.hairline, borderColor: t.color.border,
                 shadowColor: t.color.shadow, ...t.shadow.card }
  const behind = Math.min(2, waiting)
  const peek = t.space.md // how far each card behind shows below the one in front, and how much narrower it is per side
  const reduced = useReducedMotion()
  // "Is Arjun still going to send Arjun the link" says the name twice: the question already has it
  const action = item.owner === 'me' ? lower(item.action) : withoutName(lower(item.action), item.name)
  return (
    <View style={{ marginHorizontal: t.layout.gutter, paddingBottom: behind * peek }}>
      {/* the stack behind: each a little narrower and lower, as in the redesign */}
      {[2, 1].filter((i) => i <= behind).map((i) => (
        <View key={i} pointerEvents="none" style={[card, { position: 'absolute', left: i * peek, right: i * peek, top: 0, bottom: (behind - i) * peek, opacity: 1 - i * 0.12 }]} />
      ))}
      <Animated.View key={`${item.name}${item.action}`} entering={reduced ? undefined : rise(t.motion.base, t.space.md)}
                     style={[card, { paddingHorizontal: t.layout.cardPadding, paddingBottom: t.layout.cardPadding, gap: t.space.lg }]}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: t.space.xs, paddingVertical: t.space.md,
                       borderBottomWidth: t.stroke.hairline, borderBottomColor: t.color.border }}>
          <Icon name="sparkles" size="xs" tone="primary" />
          <Text variant="smallStrong">Still on?</Text>
          {onSkip ? (
            <Press accessibilityRole="button" accessibilityLabel="Skip" onPress={onSkip} hitSlop={10} style={{ position: 'absolute', right: 0 }}>
              <Text variant="small" tone="tertiary">Skip</Text>
            </Press>
          ) : null}
        </View>
        <View style={{ alignItems: 'center', gap: t.space.sm }}>
          <Text variant="heading" align="center">
            {item.owner === 'me' ? 'Are you still going to ' : `Is ${first} still going to `}
            <Text variant="heading" tone="accent">{action}</Text>
            ?
          </Text>
          {item.source_text ? (
            <Text variant="small" tone="tertiary" align="center" numberOfLines={2}>“{item.source_text}”</Text>
          ) : null}
        </View>
        <View style={{ flexDirection: 'row', backgroundColor: t.color.background, borderRadius: t.radius.lg, borderWidth: t.stroke.hairline,
                       borderColor: t.color.border }}>
          {[['Said', `${ago(item.source_ts)} ago`], [item.owner === 'me' ? 'Owed to' : 'Owed by', first]].map(([label, value], i) => (
            <View key={label} style={{ flex: 1, alignItems: 'center', paddingVertical: t.space.md, borderLeftWidth: i ? t.stroke.hairline : 0, borderLeftColor: t.color.border }}>
              <Text variant="caption" tone="secondary">{label}</Text>
              <Text variant="headingSmall">{value}</Text>
            </View>
          ))}
        </View>
        <View style={{ gap: t.space.sm }}>
          <Button label={yes.label} variant="warm" onPress={yes.onPress} />
          <Button label={no.label} variant="soft" onPress={no.onPress} />
        </View>
      </Animated.View>
    </View>
  )
}
