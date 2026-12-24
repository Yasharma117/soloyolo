import { useEffect, useState } from 'react'
import { StyleSheet } from 'react-native'
import Animated, { useAnimatedProps, useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withSequence, withTiming, Easing } from 'react-native-reanimated'
import Svg, { Path } from 'react-native-svg'
import { scheduleOnRN } from 'react-native-worklets'
import { ease } from '../../motion/ease'
import { useTheme } from '../../theme'
import { size } from '../../tokens'
import { MarkFace, SmileGradient } from './Mark'
import { MARK } from './paths'

const APath = Animated.createAnimatedComponent(Path)
const { check, lid, arms, stroke } = MARK
const RAD = Math.PI / 180

/** The width the native launch screen draws its image at (app.json, expo-splash-screen imageWidth). The overlay draws
 *  the same mark at the same width in the same place, so the hand-off from the native splash doesn't jump. */
export const LAUNCH_MARK_SIZE = size.launchMark

/**
 * What follows the native launch screen: the same mark, which winks once (the check drops flat onto the lid line and
 * folds back up, about half a second), then fades into the app. With Reduce Motion on it only fades.
 * `onShown` runs once it is on screen: hide the native splash there, so nothing flashes between the two.
 */
export function LaunchWink({ onShown }: { onShown?: () => void }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const [gone, setGone] = useState(false)
  const flat = useSharedValue(0) // 0: the check, 1: lying flat on the lid line
  const fade = useSharedValue(1)

  useEffect(() => {
    const finish = () => { console.log(`[wink-clip] overlay gone reduced=${String(reduced)}`); setGone(true) } // clips branch only
    const out = () => { fade.value = withTiming(0, { duration: t.motion.base, easing: ease.exit }, (ok) => { if (ok) scheduleOnRN(finish) }) }
    if (reduced) out()
    else {
      flat.value = withDelay(t.motion.launchBeat, withSequence(
        withTiming(1, { duration: t.motion.blink, easing: Easing.in(Easing.quad) }),
        withTiming(0, { duration: t.motion.fold, easing: ease.fold }, (ok) => { if (ok) scheduleOnRN(out) }),
      ))
    }
    // if an animation is ever cut short, the overlay still goes away
    const id = setTimeout(finish, t.motion.launchBeat + t.motion.blink + t.motion.fold + t.motion.slow * 3)
    return () => clearTimeout(id)
  }, [])

  const checkProps = useAnimatedProps(() => {
    const p = flat.value
    const vx = check.vertex[0] + (lid.vertex[0] - check.vertex[0]) * p
    const vy = check.vertex[1] + (lid.vertex[1] - check.vertex[1]) * p
    const sa = (arms.shortAngle + (180 - arms.shortAngle) * p) * RAD
    const la = (arms.longAngle + (0 - arms.longAngle) * p) * RAD
    const sl = arms.short + (lid.short - arms.short) * p
    const ll = arms.long + (lid.long - arms.long) * p
    return { d: `M${vx + Math.cos(sa) * sl} ${vy + Math.sin(sa) * sl} L${vx} ${vy} L${vx + Math.cos(la) * ll} ${vy + Math.sin(la) * ll}` }
  })
  const veil = useAnimatedStyle(() => ({ opacity: fade.value }))

  if (gone) return null
  return (
    <Animated.View pointerEvents="none" onLayout={onShown} accessible={false} importantForAccessibility="no-hide-descendants"
                   style={[StyleSheet.absoluteFill, { backgroundColor: t.color.background, alignItems: 'center', justifyContent: 'center' }, veil]}>
      <Svg width={LAUNCH_MARK_SIZE} height={LAUNCH_MARK_SIZE} viewBox="0 0 1024 1024">
        <SmileGradient id="launch-smile" />
        <MarkFace gradientId="launch-smile" />
        <APath animatedProps={checkProps} fill="none" stroke={t.color.markInk} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" />
      </Svg>
    </Animated.View>
  )
}
