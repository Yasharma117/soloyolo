import { useEffect } from 'react'
import Animated, { interpolateColor, ReduceMotion, useAnimatedStyle, useSharedValue, withTiming } from 'react-native-reanimated'
import { ease, haptic, Press } from '../../motion'
import { size } from '../../tokens'
import { useTheme } from '../../theme'

const { width: W, height: H, knob: KNOB } = size.toggle

/**
 * On or off, for a setting that takes effect at once (no Save). On is the inverse fill, not green: green means Done.
 * Put it in a NavRow's `trailing`; `label` names the setting for screen readers.
 */
export function Toggle({ value, onChange, label, disabled }: { value: boolean; onChange: (v: boolean) => void; label: string; disabled?: boolean }) {
  const t = useTheme()
  const inset = t.space.xxs
  const edge = t.stroke.hairline
  const travel = W - KNOB - (inset + edge) * 2 // the knob runs from one inner edge of the track to the other
  const p = useSharedValue(value ? 1 : 0)
  useEffect(() => {
    p.value = withTiming(value ? 1 : 0, { duration: t.motion.fast, easing: ease.focus, reduceMotion: ReduceMotion.System })
  }, [value, p, t.motion.fast])
  const track = useAnimatedStyle(() => ({ backgroundColor: interpolateColor(p.value, [0, 1], [t.color.surfaceRaised, t.color.inverse]) }))
  const knob = useAnimatedStyle(() => ({
    transform: [{ translateX: p.value * travel }],
    backgroundColor: interpolateColor(p.value, [0, 1], [t.color.surface, t.color.onInverse]),
  }))
  const flip = () => {
    haptic.tick()
    onChange(!value)
  }
  return (
    <Press accessibilityRole="switch" accessibilityLabel={label} accessibilityState={{ checked: value, disabled }} aria-checked={value} disabled={disabled}
           onPress={flip} hitSlop={8} style={{ opacity: disabled ? t.opacity.disabled : 1 }}>
      <Animated.View style={[{ width: W, height: H, borderRadius: t.radius.pill, padding: inset, borderWidth: edge, borderColor: t.color.border }, track]}>
        <Animated.View style={[{ width: KNOB, height: KNOB, borderRadius: t.radius.pill, shadowColor: t.color.shadow, shadowOpacity: 0.18, shadowRadius: 3,
                                 shadowOffset: { width: 0, height: 1 }, elevation: 2 }, knob]} />
      </Animated.View>
    </Press>
  )
}
