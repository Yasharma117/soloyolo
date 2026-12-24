// The Done flight: the person's avatar lifts off where it was and arcs into the leading slot of the toast that says
// it's done, so the toast shows whose promise it was. Drawn in an overlay that never takes a touch.
import { useEffect, useRef, useState, type ComponentRef } from 'react'
import { StyleSheet, View } from 'react-native'
import Animated, { useAnimatedStyle, useSharedValue, withSpring, withTiming } from 'react-native-reanimated'
import { scheduleOnRN } from 'react-native-worklets'
import { ease } from '../../motion'
import { useTheme } from '../../theme'
import { Avatar, AVATAR_SIZE } from '../Avatar/Avatar'

/** Where a flight starts: the avatar's centre in window coordinates, its size in points, and whose it is. */
export type FlyFrom = { x: number; y: number; size: number; name: string }

type AvatarSize = keyof typeof AVATAR_SIZE

/** The orb size nearest to a measured size, so the copy that flies looks like the avatar it lifted off. */
export function nearestAvatar(points: number): AvatarSize {
  let best: AvatarSize = 'md'
  for (const k of Object.keys(AVATAR_SIZE) as AvatarSize[]) {
    if (Math.abs(AVATAR_SIZE[k] - points) < Math.abs(AVATAR_SIZE[best] - points)) best = k
  }
  return best
}

/**
 * The copy in flight. `to` is the slot's centre in the coordinates of the overlay's parent (the toast's parent), or
 * null until the toast has laid out; the copy waits on its start point until then. It travels on a parabola whose
 * height is `gesture.arc` of the distance, clamped to arcMin..arcMax, over `motion.flight`, shrinking from the size it
 * lifted off at to the slot's size, and calls `onLand` once, when it arrives.
 */
export function Flight({ from, to, slot, onLand }: { from: FlyFrom; to: { x: number; y: number } | null; slot: AvatarSize; onLand: () => void }) {
  const t = useTheme()
  const ref = useRef<ComponentRef<typeof View>>(null)
  // `from` is in window coordinates; the overlay's own window origin turns it into ours (it is not 0,0 inside the web
  // preview's phone frame). Until it is measured, assume the overlay starts at the window's corner, as on a phone.
  const [origin, setOrigin] = useState<{ x: number; y: number } | null>(null)
  const land = useRef(onLand)
  land.current = onLand
  const started = useRef(false)
  const p = useSharedValue(0)
  const fly = nearestAvatar(from.size)
  const px = AVATAR_SIZE[fly]
  const sx = from.x - (origin?.x ?? 0)
  const sy = from.y - (origin?.y ?? 0)
  const ex = to?.x ?? sx
  const ey = to?.y ?? sy
  const lift = Math.min(t.gesture.arcMax, Math.max(t.gesture.arcMin, t.gesture.arc * Math.hypot(ex - sx, ey - sy)))
  const s0 = from.size / px
  const s1 = AVATAR_SIZE[slot] / px
  const ready = !!origin && !!to
  useEffect(() => {
    if (!ready || started.current) return
    started.current = true
    const arrived = () => land.current()
    p.value = withTiming(1, { duration: t.motion.flight, easing: ease.focus }, (done) => { if (done) scheduleOnRN(arrived) })
  }, [ready, p, t.motion.flight])
  const style = useAnimatedStyle(() => {
    const k = p.value
    return {
      transform: [
        { translateX: sx + (ex - sx) * k - px / 2 },
        { translateY: sy + (ey - sy) * k - lift * 4 * k * (1 - k) - px / 2 }, // 4k(1-k) peaks at 1 halfway
        { scale: s0 + (s1 - s0) * k },
      ],
    }
  }, [sx, sy, ex, ey, lift, px, s0, s1])
  return (
    <View ref={ref} pointerEvents="none" style={StyleSheet.absoluteFill}
          onLayout={() => ref.current?.measureInWindow((x, y) => setOrigin({ x, y }))}>
      <Animated.View style={[{ position: 'absolute', left: 0, top: 0 }, style]}>
        <Avatar name={from.name} size={fly} />
      </Animated.View>
    </View>
  )
}

/**
 * The avatar in the toast's leading slot. Arriving from a flight it lands squashed (wide and short) and settles on
 * `spring.pop`; shown without one (reduced motion) it is simply there.
 */
export function Seated({ name, size, landing }: { name: string; size: AvatarSize; landing: boolean }) {
  const t = useTheme()
  const x = useSharedValue(landing ? t.scale.squashX : 1)
  const y = useSharedValue(landing ? t.scale.squashY : 1)
  useEffect(() => {
    if (!landing) return
    x.value = withSpring(1, t.spring.pop)
    y.value = withSpring(1, t.spring.pop)
  }, [landing, x, y, t.spring.pop])
  const style = useAnimatedStyle(() => ({ transform: [{ scaleX: x.value }, { scaleY: y.value }] }))
  return (
    <Animated.View style={style}>
      <Avatar name={name} size={size} />
    </Animated.View>
  )
}
