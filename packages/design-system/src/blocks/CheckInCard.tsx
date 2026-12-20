import { useCallback, useEffect, useRef, useState, type ComponentProps, type ReactNode } from 'react'
import { useWindowDimensions, View, type TextLayoutEvent } from 'react-native'
import { GestureDetector, usePanGesture } from 'react-native-gesture-handler'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withSpring, withTiming, type EntryAnimationsValues } from 'react-native-reanimated'
import { scheduleOnRN } from 'react-native-worklets'
import { Button } from '../components/Button/Button'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { ease, haptic, Press } from '../motion'
import type { spring as springs } from '../tokens'
import { useTheme } from '../theme'
import { withoutName } from './PromiseSentence'
import { ago, type PromiseItem } from './types'

type TextLayoutLine = TextLayoutEvent['nativeEvent']['lines'][number]

const lower = (s: string) => (s.length > 1 && s[1] === s[1]!.toLowerCase() ? s[0]!.toLowerCase() + s.slice(1) : s)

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
 * action and one soft one. When more are waiting, cards stack behind it, so the pile reads at a glance.
 *
 * soloyolo assumes quiet things are done; this is the calm way to catch the one that isn't.
 *
 * Motion: when the front card goes, the next steps forward from the stack on `spring.settle`. The count lives in
 * the section label above the deck, so the card doesn't repeat it. A sideways drag on the front card can only Skip, never answer: it tilts with the drag, commits past
 * `gesture.deckCommit` or faster than `gesture.deckVelocity` (one tick at the line) and flies off; short of that it
 * springs back. Skip and both answers still work by tap. A vertical drag stays the screen's scroll.
 */
export function CheckInCard({ item, waiting = 0, yes, no, onSkip, crossed, onCrossed }: {
  item: PromiseItem
  /** Just answered "It's done": a pen line crosses the question off, line by line, left to right, over
   *  `motion.crossOff`, so you see it go as done rather than just vanish. Drawn as its own line, because Android draws no
   *  strike-through on text here. With reduced motion the line is simply there. */
  crossed?: boolean
  /** Called once the line is drawn and has held for `motion.slow`: the time to bring the next card. */
  onCrossed?: () => void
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
  const [lines, setLines] = useState<TextLayoutLine[]>([])
  const [box, setBox] = useState({ width: 0, height: 0 })
  // "Is Arjun still going to send Arjun the link" says the name twice: the question already has it
  const action = item.owner === 'me' ? lower(item.action) : withoutName(lower(item.action), item.name)
  return (
    <View style={{ marginHorizontal: t.layout.gutter, paddingBottom: behind * peek }}>
      {/* the stack behind: each a little narrower and lower, as in the redesign */}
      {[2, 1].filter((i) => i <= behind).map((i) => (
        <View key={i} pointerEvents="none" style={[card, { position: 'absolute', left: i * peek, right: i * peek, top: 0, bottom: (behind - i) * peek, opacity: 1 - i * 0.12 }]} />
      ))}
      <Front key={`${item.name}${item.action}`} onSkip={onSkip} enter={reduced ? undefined : stepForward(peek, t.spring.settle)}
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
          <View>
            <Text variant="heading" align="center" tone={crossed ? 'tertiary' : 'primary'} onTextLayout={(e) => setLines(e.nativeEvent.lines)}
                  onLayout={(e) => setBox({ width: e.nativeEvent.layout.width, height: e.nativeEvent.layout.height })}>
              {item.owner === 'me' ? 'Are you still going to ' : `Is ${first} still going to `}
              <Text variant="heading" tone={crossed ? 'success' : 'accent'}>{action}</Text>
              ?
            </Text>
            {crossed ? <Strike lines={strikeLines(lines, box, t.type.heading.lineHeight)} onDone={onCrossed} /> : null}
          </View>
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
      </Front>
    </View>
  )
}

/**
 * The front card: steps forward when it mounts, and a sideways drag skips it. Its own component, keyed by the item,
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

type Stroke = { x: number; y: number; width: number }

/**
 * Where each stroke goes: one per line of the question. The count comes from the block's height, since on Android
 * `onTextLayout` can report fewer lines than are drawn (seen on the CI emulator). Where it reports them all, each
 * stroke takes its line's own width; otherwise strokes span the block, inset like centred text.
 */
function strikeLines(lines: TextLayoutLine[], box: { width: number; height: number }, pitch: number): Stroke[] {
  if (!box.width) return lines.map((l) => ({ x: l.x, y: l.y, width: l.width }))
  const n = Math.max(1, Math.round(box.height / pitch))
  const exact = lines.length === n
  return Array.from({ length: n }, (_, i) => {
    const l = exact ? lines[i]! : null
    const width = l ? l.width : box.width * 0.86
    return { x: l ? l.x : (box.width - width) / 2, y: i * pitch, width }
  })
}

/** The pen line crossing the question off: one stroke per line of text, drawn in reading order across `motion.crossOff`. */
function Strike({ lines, onDone }: { lines: Stroke[]; onDone?: () => void }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const total = lines.reduce((n, l) => n + l.width, 0)
  const done = useRef(onDone)
  useEffect(() => { done.current = onDone }, [onDone])
  const beat = t.motion.slow
  // after the last line is drawn, a beat to see it; with nothing to draw (or reduced motion), just the beat
  const finish = useCallback(() => { setTimeout(() => done.current?.(), beat) }, [beat])
  useEffect(() => { if (reduced || !total) finish() }, [reduced, total, finish])
  let start = 0
  return (
    <>
      {lines.map((l, i) => {
        const at = total ? (start / total) * t.motion.crossOff : 0
        const span = total ? (l.width / total) * t.motion.crossOff : 0
        start += l.width
        return <StrikeLine key={i} line={l} delay={at} duration={span} reduced={reduced} onDrawn={i === lines.length - 1 ? finish : undefined} />
      })}
    </>
  )
}

function StrikeLine({ line, delay, duration, reduced, onDrawn }: { line: Stroke; delay: number; duration: number; reduced: boolean; onDrawn?: () => void }) {
  const t = useTheme()
  const p = useSharedValue(reduced ? 1 : 0)
  useEffect(() => {
    if (reduced) return
    p.value = withDelay(delay, withTiming(1, { duration, easing: ease.focus }, (ok) => { if (ok && onDrawn) scheduleOnRN(onDrawn) }))
  }, [p, delay, duration, reduced, onDrawn])
  const draw = useAnimatedStyle(() => ({ width: line.width * p.value }))
  return (
    <Animated.View pointerEvents="none" style={[{ position: 'absolute', left: line.x, top: line.y + t.type.heading.lineHeight * 0.55,
                                                  height: t.stroke.thick, borderRadius: t.radius.pill, backgroundColor: t.color.success }, draw]} />
  )
}
