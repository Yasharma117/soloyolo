import { useEffect, useState } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, { ReduceMotion, cancelAnimation, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withSpring, withTiming } from 'react-native-reanimated'
import { Icon, NetworkIcon } from '../components/Icon/Icon'
import { RollingNumber } from '../components/RollingNumber/RollingNumber'
import { Text } from '../components/Text/Text'
import { ease } from '../motion'
import { useTheme } from '../theme'
import type { StepState } from './OnboardingStep'

// A count said inside the headline ("Found 2 promises so far") or alone as a stage's value ("780").
const COUNT = /^(\D*?)(\d[\d,]*)(\D*)$/
const ALL_COUNT = /^\d[\d,]*$/

/** The working stage's mark: a ring that widens from the icon and fades, over and over, while the stage runs. */
function Ring() {
  const t = useTheme()
  const reduced = useReducedMotion()
  const k = useSharedValue(0)
  const widest = t.scale.ringTo
  useEffect(() => {
    if (reduced) return
    k.value = withRepeat(withTiming(1, { duration: t.motion.pulse, easing: ease.out }), -1, false)
    return () => cancelAnimation(k)
  }, [reduced, k, t.motion.pulse])
  // It starts as the icon's own outline at full strength (never from nothing) and fades as it grows.
  const ring = useAnimatedStyle(() => ({ opacity: 1 - k.value, transform: [{ scale: 1 + (widest - 1) * k.value }] }))
  if (reduced) return null
  return <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: t.radius.pill, borderWidth: t.stroke.thin, borderColor: t.color.accent }, ring]} />
}

/** One stage. When it turns done, its tick pops in once (0.8 to 1 on spring.pop); one already done on arrival doesn't. */
function Stage({ stage: s, first }: { stage: ImportStage; first: boolean }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  // counts the times this stage has turned done while on screen; each one pops the tick
  const [seen, setSeen] = useState({ state: s.state, pops: 0 })
  if (seen.state !== s.state) setSeen({ state: s.state, pops: s.state === 'done' ? seen.pops + 1 : seen.pops })
  const pop = useSharedValue(1)
  useEffect(() => {
    if (reduced || !seen.pops) return
    pop.value = t.scale.popFrom
    pop.value = withSpring(1, t.spring.pop)
  }, [seen.pops, reduced, pop, t.scale.popFrom, t.spring.pop])
  const popped = useAnimatedStyle(() => ({ transform: [{ scale: pop.value }] }))
  const muted = s.state === 'later'
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.md, paddingHorizontal: t.space.lg, paddingVertical: t.space.md,
                   borderTopWidth: first ? 0 : t.stroke.hairline, borderTopColor: t.color.border }}>
      <Animated.View style={popped}>
        {s.state === 'now' ? <Ring /> : null}
        <Icon name={s.state === 'done' ? 'checkmark-circle' : s.state === 'now' ? 'time-outline' : 'ellipse-outline'} size="lg"
              tone={s.state === 'done' ? 'success' : s.state === 'now' ? 'accent' : 'tertiary'} />
      </Animated.View>
      <Text variant={s.state === 'now' ? 'bodyStrong' : 'body'} tone={muted ? 'tertiary' : 'primary'} style={{ flex: 1 }}>{s.label}</Text>
      {s.value ? (ALL_COUNT.test(s.value) ? <RollingNumber value={s.value} tone={muted ? 'tertiary' : 'secondary'} />
                                          : <Text variant="body" tone={muted ? 'tertiary' : 'secondary'}>{s.value}</Text>) : null}
    </View>
  )
}


export type ImportStage = { label: string; state: StepState; /** What it found: "312", "4 promises". */ value?: string }

/**
 * An export being read. The headline is the running count, said as a finding ("Found 4 promises so far", after
 * Brink), over a thin bar; under it the stages, each ticked as it finishes with what it found (Blinkist's checklist).
 * `skipped` says what was left out and why, so a low count isn't a mystery.
 */
export function ImportProgress({ network, headline, detail, progress, stages, skipped }: {
  network: string; headline: string; detail?: string; /** 0 to 1. */ progress: number; stages: ImportStage[]; skipped?: string
}) {
  const t = useTheme()
  const p = useSharedValue(progress)
  useEffect(() => {
    p.value = withTiming(Math.min(1, Math.max(0, progress)), { duration: t.motion.slow, reduceMotion: ReduceMotion.System })
  }, [progress, p, t.motion.slow])
  const fill = useAnimatedStyle(() => ({ width: `${p.value * 100}%` }))
  // The running count in the headline rolls as it grows; the words around it stay put.
  const count = COUNT.exec(headline)
  return (
    <View style={{ gap: t.space.xl }}>
      <View style={{ alignItems: 'center', gap: t.space.md, paddingTop: t.space.lg, paddingHorizontal: t.layout.rowPaddingX }}>
        <View style={{ width: t.size.tile, height: t.size.tile, borderRadius: t.radius.xl, alignItems: 'center', justifyContent: 'center', backgroundColor: t.color.surface,
                       shadowColor: t.color.shadow, ...t.shadow.card }}>
          <NetworkIcon network={network} size="xxl" />
        </View>
        {count ? <RollingNumber value={count[2]!} before={count[1]} after={count[3]} variant="headline" center accessibilityLiveRegion="polite" />
               : <Text variant="headline" align="center" accessibilityLiveRegion="polite">{headline}</Text>}
        {detail ? <Text variant="body" tone="secondary" align="center">{detail}</Text> : null}
        <View accessibilityRole="progressbar" accessibilityValue={{ min: 0, max: 100, now: Math.round(progress * 100) }}
              style={{ alignSelf: 'stretch', height: t.size.progress, borderRadius: t.radius.xs, backgroundColor: t.color.surfaceRaised, overflow: 'hidden', marginTop: t.space.xs }}>
          <Animated.View style={[{ height: t.size.progress, borderRadius: t.radius.xs, backgroundColor: t.color.inverse }, fill]} />
        </View>
      </View>
      {/* grouped like a SectionCard, so it sits on the gutter with the screen's other groups */}
      <View style={{ marginHorizontal: t.layout.gutter, backgroundColor: t.color.surface, borderRadius: t.radius.xl, borderWidth: t.stroke.hairline,
                     borderColor: t.color.border, overflow: 'hidden' }}>
        {stages.map((s, i) => <Stage key={s.label} stage={s} first={!i} />)}
      </View>
      {skipped ? <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.rowPaddingX }}>{skipped}</Text> : null}
    </View>
  )
}
