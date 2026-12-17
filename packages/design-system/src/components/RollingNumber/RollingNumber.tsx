// A count that rolls rather than recounts (after Telegram's numeric text): when the value changes, only the characters
// that changed move. The old one leaves by `gesture.roll` of the line height and fades; the new one arrives from the
// other side, up when the count grows, down when it shrinks, left to right `motion.roll` apart, on the UI thread.
// The first render shows the number as it is: a screen shouldn't recount every time it's opened.
import { useLayoutEffect, useState } from 'react'
import { View, type TextStyle } from 'react-native'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withTiming } from 'react-native-reanimated'
import { ease } from '../../motion'
import { useTheme } from '../../theme'
import type { TypeVariant } from '../../tokens'
import { Text, type TextPropsDS } from '../Text/Text'

type Change = { from: string; to: string; dir: 1 | -1; delay: number }

// Digits keep one width, so a 1 turning into an 8 doesn't nudge the rest of the line.
const TABULAR: TextStyle = { fontVariant: ['tabular-nums'] }

function Slot({ change, variant, tone }: { change: Change; variant: TypeVariant; tone: TextPropsDS['tone'] }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const p = useSharedValue(1)
  const lift = t.type[variant].lineHeight * t.gesture.roll
  const faint = t.opacity.muted
  // Runs before paint, so the new character never flashes in place before it rolls in.
  useLayoutEffect(() => {
    if (reduced || change.from === change.to) return
    p.value = 0
    p.value = withDelay(change.delay, withTiming(1, { duration: t.motion.base, easing: ease.out }))
  }, [change, reduced, p, t.motion.base])
  const outgoing = useAnimatedStyle(() => ({ opacity: 1 - p.value, transform: [{ translateY: -change.dir * lift * p.value }] }))
  // The new character comes in at muted strength, never from nothing: if the frame stalls it is still there to read.
  const incoming = useAnimatedStyle(() => ({ opacity: faint + (1 - faint) * p.value,
                                             transform: [{ translateY: change.dir * lift * (1 - p.value) }] }))
  const moving = !reduced && change.from !== change.to
  return (
    <View>
      <Animated.View style={incoming}>
        <Text variant={variant} tone={tone} style={TABULAR}>{change.to}</Text>
      </Animated.View>
      {moving && change.from ? (
        <Animated.View pointerEvents="none" style={[{ position: 'absolute', left: 0, top: 0 }, outgoing]}>
          <Text variant={variant} tone={tone} style={TABULAR}>{change.from}</Text>
        </Animated.View>
      ) : null}
    </View>
  )
}

const numeric = (s: string) => Number(s.replace(/[^\d.-]/g, ''))

export type RollingNumberProps = {
  /** A count, or text already formatted ("1,240"). */
  value: number | string
  format?: (n: number) => string
  /** Static words before and after it, in the same line and type: "Found ", " promises so far". */
  before?: string
  after?: string
  variant?: TypeVariant
  tone?: TextPropsDS['tone']
  /** Centre the line and let it wrap between its parts (a centred headline). */
  center?: boolean
  accessibilityLiveRegion?: 'none' | 'polite' | 'assertive'
}

/**
 * A number that rolls when it changes. Screen readers and tests read it as one plain string (`before` + the number +
 * `after`), never digit by digit. With reduced motion the new value simply shows.
 */
export function RollingNumber({ value, format = String, before, after, variant = 'body', tone = 'primary', center, accessibilityLiveRegion }: RollingNumberProps) {
  const t = useTheme()
  const text = typeof value === 'number' ? format(value) : value
  // Characters line up from the right, so 9 to 10 rolls the last place and brings a 1 in on the left.
  const [state, setState] = useState(() => ({ text, slots: [...text].map((c): Change => ({ from: c, to: c, dir: 1, delay: 0 })) }))
  if (state.text !== text) {
    const a = [...state.text]
    const b = [...text]
    const len = Math.max(a.length, b.length)
    const was = numeric(state.text)
    const now = numeric(text)
    const dir: 1 | -1 = Number.isFinite(was) && Number.isFinite(now) && now < was ? -1 : 1
    let changed = 0
    const slots: Change[] = []
    for (let i = 0; i < len; i++) {
      const from = a[a.length - len + i] ?? ''
      const to = b[b.length - len + i] ?? ''
      if (!to) continue
      slots.push({ from, to, dir, delay: from === to ? 0 : changed++ * t.motion.roll })
    }
    setState({ text, slots })
  }
  const label = `${before ?? ''}${text}${after ?? ''}`
  // a space at either end of the words becomes a no-break space, so it isn't trimmed off against the number
  const words = (s?: string) => (s ? <Text variant={variant} tone={tone} style={{ flexShrink: 1, textAlign: center ? 'center' : undefined }}>{s.replace(/^ | $/g, '\u00a0')}</Text> : null)
  return (
    <View accessible accessibilityRole="text" accessibilityLabel={label} accessibilityLiveRegion={accessibilityLiveRegion}
          style={{ flexDirection: 'row', flexWrap: center ? 'wrap' : undefined, justifyContent: center ? 'center' : undefined }}>
      {words(before)}
      <View importantForAccessibility="no-hide-descendants" accessibilityElementsHidden style={{ flexDirection: 'row' }}>
        {state.slots.map((s, i) => <Slot key={state.slots.length - i} change={s} variant={variant} tone={tone} />)}
      </View>
      {words(after)}
    </View>
  )
}
