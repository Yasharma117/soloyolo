import { useEffect, useRef, type ComponentProps, type ReactNode } from 'react'
import { useWindowDimensions, View } from 'react-native'
import { GestureDetector, usePanGesture } from 'react-native-gesture-handler'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, type EntryAnimationsValues } from 'react-native-reanimated'
import { scheduleOnRN } from 'react-native-worklets'
import { Button } from '../components/Button/Button'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { haptic, Press } from '../motion'
import type { spring as springs } from '../tokens'
import { useTheme } from '../theme'
import { lowerFirst, withoutName } from './PromiseSentence'
import { agoText, type PromiseItem } from './types'

// The card behind steps forward: it starts where the first card of the stack sits (narrower by `peek` a side, `peek`
// lower) and springs to the front. Only position and scale move, never opacity: on an Android with animations off a
// layout animation can stop at its first frame, and a fade that stops there would leave the card blank.
const stepForward = (peek: number, settle: typeof springs.settle) => (values: EntryAnimationsValues) => {
  'worklet'
  const from = values.targetWidth > 0 ? 1 - (2 * peek) / values.targetWidth : 1
  return {
    initialValues: { transform: [{ translateY: peek }, { scale: from }] },
    animations: { transform: [{ translateY: withSpring(0, settle) }, { scale: withSpring(1, settle) }] },
  }
}

export type CheckInAction = { label: string; onPress: () => void }

/**
 * One quiet promise, asked about plainly: "Is <it> still on?" (from the Atoms redesign's check-in, "Is Read 10 pages
 * still working for you?"). An eyebrow, the question with the promise picked out, two facts side by side, one warm
 * action and one soft one. The eyebrow says why it is asked (it went quiet); the section label above asks "Still on?", so
 * the card does not repeat it. When more are waiting, cards stack behind it, so the pile reads at a glance.
 *
 * soloyolo assumes quiet things are done; this is the calm way to catch the one that isn't.
 *
 * Motion: when the front card goes, the next steps forward from the stack on `spring.settle`. A sideways drag on the
 * front card can only Skip, never answer: it tilts with the drag, commits past
 * `gesture.deckCommit` or faster than `gesture.deckVelocity` (one tick at the line) and flies off; short of that it
 * springs back. Skip and both answers still work by tap. A vertical drag stays the screen's scroll.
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
  const action = item.owner === 'me' ? lowerFirst(item.action) : withoutName(lowerFirst(item.action), item.name)
  return (
    <View style={{ marginHorizontal: t.layout.gutter, paddingBottom: behind * peek }}>
      {/* the stack behind: each a little narrower and lower, as in the redesign */}
      {[2, 1].filter((i) => i <= behind).map((i) => (
        <View key={i} pointerEvents="none" style={[card, { position: 'absolute', left: i * peek, right: i * peek, top: 0, bottom: (behind - i) * peek, opacity: 1 - i * t.opacity.stackStep }]} />
      ))}
      <Front key={`${item.owner}:${item.name}:${item.action}:${item.source_ts}`} onSkip={onSkip} enter={reduced ? undefined : stepForward(peek, t.spring.settle)}
             style={[card, { paddingHorizontal: t.layout.cardPadding, paddingBottom: t.layout.cardPadding, gap: t.space.lg }]}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: t.space.xs, paddingVertical: t.space.md,
                       borderBottomWidth: t.stroke.hairline, borderBottomColor: t.color.border }}>
          <Icon name="sparkles" size="xs" tone="primary" />
          <Text variant="smallStrong">Went quiet</Text>
          {onSkip ? (
            <Press accessibilityRole="button" accessibilityLabel="Skip" onPress={onSkip} hitSlop={t.space.xs}
                   style={{ position: 'absolute', right: 0, top: 0, bottom: 0, minWidth: t.size.touch, alignItems: 'flex-end', justifyContent: 'center' }}>
              <Text variant="small" tone="tertiary">Skip</Text>
            </Press>
          ) : null}
        </View>
        <View style={{ alignItems: 'center', gap: t.space.sm }}>
          {/* a promise reads as a sentence, in the serif, its owed words underlined as on PromiseCard */}
          <Text variant="sentence" align="center">
            <Text variant="sentence" tone="secondary">{item.owner === 'me' ? 'Are you still going to ' : `Is ${first} still going to `}</Text>
            <Text variant="sentence" style={{ textDecorationLine: 'underline', textDecorationColor: t.color.accent }}>{action}</Text>
            ?
          </Text>
          {item.source_text ? (
            <Text variant="small" tone="tertiary" align="center" numberOfLines={2}>“{item.source_text}”</Text>
          ) : null}
        </View>
        <View style={{ flexDirection: 'row', backgroundColor: t.color.background, borderRadius: t.radius.lg, borderWidth: t.stroke.hairline,
                       borderColor: t.color.border }}>
          {[['Said', agoText(item.source_ts)], [item.owner === 'me' ? 'Owed to' : 'Owed by', first]].map(([label, value], i) => (
            <View key={label} style={{ flex: 1, alignItems: 'center', paddingVertical: t.space.md, borderLeftWidth: i ? t.stroke.hairline : 0, borderLeftColor: t.color.border }}>
              <Text variant="caption" tone="secondary">{label}</Text>
              <Text variant="subheading">{value}</Text>
            </View>
          ))}
        </View>
        <View style={{ gap: t.space.sm }}>
          <Button label={yes.label} variant="warm" onPress={yes.onPress} />
          <Button label={no.label} variant="soft" onPress={no.onPress} />
        </View>
      </Front>
    </View>
  )
}

/**
 * The front card: steps forward when it mounts, and a sideways drag skips it. Its own component, keyed by the item
 * (who, what and when: two promises in the same words would otherwise share one card, left where the drag threw it),
 * so a new card starts upright at the centre. The step forward sits on the outer view and the drag on the inner one,
 * so the layout animation and the drag never write the same transform.
 */
function Front({ children, style, enter, onSkip }: {
  children: ReactNode
  style: ComponentProps<typeof View>['style']
  enter?: (values: EntryAnimationsValues) => ReturnType<ReturnType<typeof stepForward>>
  onSkip?: () => void
}) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const screen = useWindowDimensions().width
  const x = useSharedValue(0)
  const width = useSharedValue(0)
  const crossed = useSharedValue(false)
  const skip = useRef(onSkip)
  useEffect(() => { skip.current = onSkip }, [onSkip])
  const skipNow = () => skip.current?.()
  const tick = () => haptic.tick()
  const { deckCommit, deckVelocity, deckTilt } = t.gesture
  const back = t.spring.settle
  const away = t.spring.dismiss
  const pan = usePanGesture({
    enabled: !!onSkip,
    // a sideways drag takes over only once it is clearly sideways; a vertical one fails it, so the screen scrolls
    activeOffsetX: [-t.space.md, t.space.md],
    failOffsetY: [-t.space.sm, t.space.sm],
    onBegin: () => {
      'worklet'
      crossed.value = false
    },
    onUpdate: (e) => {
      'worklet'
      x.value = e.translationX
      if (!crossed.value && Math.abs(e.translationX) > deckCommit) {
        crossed.value = true
        scheduleOnRN(tick) // one tick, at the line
      }
    },
    onDeactivate: (e) => {
      'worklet'
      const flung = Math.abs(e.velocityX) > deckVelocity
      if (!flung && Math.abs(e.translationX) <= deckCommit) {
        x.value = reduced ? 0 : withSpring(0, { ...back, velocity: e.velocityX })
        return
      }
      if (!crossed.value) {
        crossed.value = true
        scheduleOnRN(tick) // a flick that skips without reaching the line still ticks once
      }
      if (reduced) {
        scheduleOnRN(skipNow)
        return
      }
      const side = flung ? Math.sign(e.velocityX) : Math.sign(e.translationX)
      x.value = withSpring(side * (screen + width.value), { ...away, velocity: e.velocityX }, (done) => {
        if (done) scheduleOnRN(skipNow)
      })
    },
  })
  const drag = useAnimatedStyle(() => ({
    transform: [
      { translateX: x.value },
      { rotate: `${reduced || width.value === 0 ? 0 : (x.value / width.value) * deckTilt}rad` },
    ],
  }))
  return (
    <Animated.View entering={enter}>
      <GestureDetector gesture={pan}>
        <Animated.View style={[style, drag]} onLayout={(e) => { width.value = e.nativeEvent.layout.width }}>
          {children}
        </Animated.View>
      </GestureDetector>
    </Animated.View>
  )
}
