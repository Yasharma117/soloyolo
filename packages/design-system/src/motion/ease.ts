import { Easing } from 'react-native-reanimated'
import { curve } from '../tokens'

/** A token curve as a Reanimated easing: `withTiming(1, { duration: t.motion.base, easing: ease.out })`. */
export const ease = {
  out: Easing.bezier(...curve.out),
  settle: Easing.bezier(...curve.settle),
  move: Easing.bezier(...curve.move),
  focus: Easing.bezier(...curve.focus),
  exit: Easing.bezier(...curve.exit),
  fold: Easing.bezier(...curve.fold),
} as const
