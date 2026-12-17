// Motion primitives. Short (under 400ms), calm, and off when the phone asks for reduced motion.
import { Children, useEffect, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated, { cancelAnimation, useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withRepeat, withSequence, withTiming, type EntryAnimationsValues } from 'react-native-reanimated'
import { ease } from '../../motion'
import { useTheme } from '../../theme'
import { gesture as gestureTokens, space } from '../../tokens'
import { Text, type TextPropsDS } from '../Text/Text'

/**
 * An entering animation that rises into place: `entering={riseIn(t.motion.base)}`.
 * Only position moves, never opacity: on an Android with animations off a layout animation can stop at its first
 * frame, and a fade that stops there leaves the view invisible.
 */
export const riseIn = (duration: number, delay = 0, distance: number = space.sm) => (values: EntryAnimationsValues) => {
  'worklet'
  void values
  return {
    initialValues: { transform: [{ translateY: distance }] },
    animations: { transform: [{ translateY: withDelay(delay, withTiming(0, { duration, easing: ease.out })) }] },
  }
}

/** Rise into place once, on mount. */
export function FadeIn({ children, delay = 0 }: { children: ReactNode; delay?: number }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  if (reduced) return <View>{children}</View>
  return <Animated.View entering={riseIn(t.motion.base, delay)}>{children}</Animated.View>
}

/** Children arrive one after another, `step` ms apart (`motion.stagger` unless set): a list landing, not popping in at once. */
export function Stagger({ children, step }: { children: ReactNode; step?: number }) {
  const t = useTheme()
  const gap = step ?? t.motion.stagger
  return <>{Children.toArray(children).map((c, i) => <FadeIn key={i} delay={i * gap}>{c}</FadeIn>)}</>
}

/** A number that counts up to its value, from 0 on every mount (the catalog's replay uses it). For a count on a
 *  screen, use RollingNumber: it shows the number at once and rolls only the digits that change. */
export function CountUp({ value, duration, format = (n: number) => String(n), ...text }: { value: number; duration?: number; format?: (n: number) => string } & TextPropsDS) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const ms = duration ?? t.motion.slow
  const [shown, setShown] = useState(reduced ? value : 0)
  useEffect(() => {
    if (reduced) return
    const start = Date.now()
    const id = setInterval(() => {
      const k = Math.min(1, (Date.now() - start) / ms)
      setShown(Math.round(value * (1 - Math.pow(1 - k, 3))))
      if (k === 1) clearInterval(id)
    }, 16) // one frame at 60 Hz
    return () => clearInterval(id)
  }, [value, ms, reduced])
  return <Text {...text}>{format(reduced ? value : shown)}</Text>
}

// How high a waiting dot hops, as a share of its pitch (its size and the gap after it): Telegram's typing dots.
const HOP = gestureTokens.hop

/** One waiting dot: it hops on `curve.focus` for one beat, rests, and goes again, `phase` ms behind the one before. */
function Dot({ phase }: { phase: number }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const y = useSharedValue(0)
  const lift = HOP * (t.size.dot.md + t.space.xs)
  useEffect(() => {
    if (reduced) return
    const half = t.motion.loaderBeat / 2
    y.value = withDelay(phase, withRepeat(withSequence(
      withTiming(-lift, { duration: half, easing: ease.focus }),
      withTiming(0, { duration: half, easing: ease.focus }),
      withTiming(0, { duration: t.motion.loaderHold }),
    ), -1))
    return () => cancelAnimation(y)
  }, [reduced, phase, lift, y, t.motion.loaderBeat, t.motion.loaderHold])
  const hop = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }))
  const dot = t.size.dot.md
  return <Animated.View style={[{ width: dot, height: dot, borderRadius: t.radius.pill, backgroundColor: t.color.accent }, hop]} />
}

/** Three dots beside "Reading your chats" (the dots are the ellipsis, so a label ends without one): each hops in turn while the screen waits, and only while it's mounted.
 *  Steady when motion is reduced. */
export function Loader({ label }: { label?: string }) {
  const t = useTheme()
  return (
    <View accessibilityRole="progressbar" accessibilityLabel={label ?? 'Loading'} style={{ alignItems: 'center', gap: t.space.sm }}>
      <View style={{ flexDirection: 'row', gap: t.space.xs }}>
        {[0, 1, 2].map((i) => <Dot key={i} phase={i * t.motion.loaderHold} />)}
      </View>
      {label ? <Text variant="small" tone="secondary">{label}</Text> : null}
    </View>
  )
}
