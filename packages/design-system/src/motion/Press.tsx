import { useState } from 'react'
import { Pressable, type PressableProps, type StyleProp, type ViewStyle } from 'react-native'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from 'react-native-reanimated'
import { useTheme } from '../theme'
import { ease } from './ease'

const AnimatedPressable = Animated.createAnimatedComponent(Pressable)

export type PressProps = Omit<PressableProps, 'style'> & {
  style?: StyleProp<ViewStyle>
  /** Added while the finger is down: a fill change for rows. Buttons and cards only scale. */
  pressedStyle?: StyleProp<ViewStyle>
  /** How far a press gives. 1 turns the scale off (a full-width row shouldn't shrink). */
  pressScale?: number
}

/**
 * Everything you can tap is a Press: it gives under the finger (to 0.97 in 100 ms) and springs back without
 * overshoot. With reduced motion it doesn't move; the pressed style still shows.
 */
export function Press({ style, pressedStyle, pressScale, onPressIn, onPressOut, children, ...rest }: PressProps) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const to = pressScale ?? t.scale.pressed
  const s = useSharedValue(1)
  const [down, setDown] = useState(false)
  const anim = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }))
  return (
    <AnimatedPressable
      {...rest}
      onPressIn={(e) => { setDown(true); if (!reduced && to < 1) s.value = withTiming(to, { duration: t.motion.press, easing: ease.focus }); onPressIn?.(e) }}
      onPressOut={(e) => { setDown(false); if (!reduced && to < 1) s.value = withSpring(1, t.spring.press); onPressOut?.(e) }}
      style={[style, down && pressedStyle, to < 1 && anim]}
    >
      {children}
    </AnimatedPressable>
  )
}
