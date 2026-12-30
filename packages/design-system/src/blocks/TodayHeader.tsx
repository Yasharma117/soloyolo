import { useEffect } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withTiming } from 'react-native-reanimated'
import { DotGrid } from '../components/DotGrid/DotGrid'
import { ease } from '../motion'
import { Row } from '../components/Stack/Stack'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

const WORDS = ['nothing', 'one thing', 'two things', 'three things']

function greeting(d: Date) {
  const h = d.getHours()
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
}

/** The top of Today (Atoms): the date as a small label, then a serif greeting that says how much is owed.
 *  `failed`: the list didn't load, so the greeting says so instead of "reading your promises...".
 *  `cleared`: you just closed the last thing on Today. The greeting says you're clear, and warm light blooms behind it
 *  once over `motion.cleared`, rising fast and settling slow, like a lamp coming on. It plays only on the change, so
 *  opening an already empty Today stays calm. With reduced motion the words change and nothing moves. */
export function TodayHeader({ count, failed, cleared, now = new Date() }: { count: number | null; failed?: boolean; cleared?: boolean; now?: Date }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const glow = useSharedValue(0)
  useEffect(() => {
    if (!cleared || reduced) return
    const rise = Math.round(t.motion.cleared * 0.3)
    glow.value = withSequence(withTiming(1, { duration: rise, easing: ease.out }), withTiming(0, { duration: t.motion.cleared - rise, easing: ease.focus }))
  }, [cleared, reduced, glow, t.motion.cleared])
  const bloom = useAnimatedStyle(() => ({ opacity: glow.value }))
  const what = count === null ? '…' : WORDS[count] ?? `${count} things`
  const date = now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })
  return (
    <View>
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: t.color.glowWarm }, bloom]} />
      <DotGrid />
      <View style={{ paddingHorizontal: t.layout.rowPaddingX, paddingTop: t.space.xl, paddingBottom: t.layout.sectionGap, gap: t.space.md }}>
        <Row gap="sm">
          <View style={{ width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill, backgroundColor: t.color.accent }} />
          <Text variant="label" tone="secondary">{date}</Text>
        </Row>
        <Text variant="headline">
          {greeting(now)},{'\n'}
          {count === null && failed
            ? <Text variant="headline" tone="tertiary">your promises didn’t load.</Text>
            : count === null
            ? <Text variant="headline" tone="tertiary">reading your promises...</Text>
            : cleared
            ? <Text variant="headline" tone="tertiary">you’re <Text variant="headline">all clear</Text> today.</Text>
            : <Text variant="headline" tone="tertiary">you have <Text variant="headline">{what}</Text> {count ? 'to do today.' : 'owed today.'}</Text>}
        </Text>
      </View>
    </View>
  )
}
