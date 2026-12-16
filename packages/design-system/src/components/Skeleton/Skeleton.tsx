import { useEffect } from 'react'
import { View } from 'react-native'
import Animated, { ReduceMotion, useAnimatedStyle, useSharedValue, withRepeat, withTiming } from 'react-native-reanimated'
import { ease } from '../../motion'
import { useTheme } from '../../theme'
import { AVATAR_SIZE } from '../Avatar/Avatar'
import { Surface } from '../Surface/Surface'

/** A placeholder line at a real line's size while data loads. It breathes, unless the phone asks for less motion. */
export function Skeleton({ width = '60%', height = 12 }: { width?: number | `${number}%`; height?: number }) {
  const t = useTheme()
  const o = useSharedValue(1)
  useEffect(() => {
    // An idle loop: one breath out takes two beats of the Loader's dots, so a screen that waits moves at one pace.
    o.value = withRepeat(withTiming(0.5, { duration: t.motion.loaderBeat * 2, easing: ease.focus, reduceMotion: ReduceMotion.System }), -1, true)
  }, [o, t.motion.loaderBeat])
  const style = useAnimatedStyle(() => ({ opacity: o.value }))
  return <Animated.View style={[{ width, height, borderRadius: t.radius.pill, backgroundColor: t.color.surfaceRaised }, style]} />
}

/** Today's card while it loads: a card Surface at PromiseCard's size and padding, so nothing jumps when it arrives. */
export function CardSkeleton() {
  const t = useTheme()
  return (
    <Surface style={{ marginHorizontal: t.layout.gutter, marginBottom: t.layout.cardGap, gap: t.layout.stackGap }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm }}>
        <Skeleton width={AVATAR_SIZE.sm} height={AVATAR_SIZE.sm} /><Skeleton width="35%" height={12} />
      </View>
      <Skeleton width="90%" height={16} /><Skeleton width="65%" height={16} />
      <Skeleton width="80%" height={12} />
    </Surface>
  )
}

/** A list row while it loads, at ListRow's padding with PersonRow's avatar: avatar, name, one line. */
export function RowSkeleton() {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', gap: t.space.md, paddingHorizontal: t.layout.rowPaddingX, paddingVertical: t.layout.rowPaddingY,
                   borderBottomWidth: t.stroke.hairline, borderBottomColor: t.color.border }}>
      <Skeleton width={AVATAR_SIZE.lg} height={AVATAR_SIZE.lg} />
      <View style={{ flex: 1, gap: t.space.sm, paddingTop: t.space.xxs }}><Skeleton width="40%" height={12} /><Skeleton width="85%" height={12} /></View>
    </View>
  )
}
