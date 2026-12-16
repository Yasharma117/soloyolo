import { useEffect } from 'react'
import { Pressable, StyleSheet } from 'react-native'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from 'react-native-reanimated'
import { useTheme } from '../../theme'

/**
 * The dimmed layer under a menu or a dialog; a tap on it closes. It fades in with a timing on a shared value, never
 * an `entering` layout animation: on an Android with animations off a layout animation can stop at its first frame,
 * and the scrim stayed clear. A timing under reduced motion jumps to its end, so the scrim is always there.
 * Hidden from accessibility: the layer above has its own Cancel or rows.
 */
export function Scrim({ onPress }: { onPress: () => void }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const shown = useSharedValue(reduced ? 1 : 0)
  useEffect(() => { shown.value = withTiming(1, { duration: t.motion.fast }) }, [shown, t.motion.fast])
  const style = useAnimatedStyle(() => ({ opacity: shown.value }))
  return (
    <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: t.color.scrim }, style]}>
      <Pressable accessible={false} importantForAccessibility="no" style={{ flex: 1 }} onPress={onPress} />
    </Animated.View>
  )
}
