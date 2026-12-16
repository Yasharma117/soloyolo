import { BlurView } from 'expo-blur'
import { useEffect, useState } from 'react'
import { Platform, Pressable, StyleSheet, View } from 'react-native'
import Animated, { ReduceMotion, useAnimatedStyle, useSharedValue, withDelay, withSequence, withTiming } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { Icon, type IconName } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { ease } from '../motion'
import { useTheme, type Theme } from '../theme'

/** Frosted glass where the platform blurs (iOS, the web); a solid bar on Android. */
const glass = Platform.OS !== 'android'

export type TabItem = { key: string; label: string; icon: IconName; iconActive: IconName; dot?: boolean }

// A floating dock across the bottom. The active tab opens into a soft pill with its label beside the icon; the
// others are icons only. On a change the pill slides and stretches to the new tab, the old label folds away, the new
// one fades in a beat later, and the icon pops.
const GROW = 2.2 // the active tab's share of the dock against 1 for the others
const LABEL_MAX = 96 // the widest an open label gets before it truncates
const glide = (t: Theme) => ({ duration: t.motion.base, easing: ease.out, reduceMotion: ReduceMotion.System })

function Tab({ item, on, share, onPress }: { item: TabItem; on: boolean; share: number; onPress: () => void }) {
  const t = useTheme()
  const g = glide(t)
  const gap = t.space.sm
  const width = useSharedValue(share)
  const open = useSharedValue(on ? 1 : 0)
  const scale = useSharedValue(1)
  useEffect(() => {
    width.value = withTiming(share, g)
  }, [share, width]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    open.value = on ? withDelay(t.motion.stagger, withTiming(1, g)) : withTiming(0, { ...g, duration: t.motion.fast })
    if (on) scale.value = withSequence(withTiming(t.scale.popFrom, { duration: 0, reduceMotion: ReduceMotion.System }), // ds-allow: an instant jump to the pop's start, not a duration
                                       withTiming(t.scale.swipeIconPeak, { ...g, duration: t.motion.fast }),
                                       withTiming(1, g))
  }, [on, open, scale]) // eslint-disable-line react-hooks/exhaustive-deps
  const box = useAnimatedStyle(() => ({ width: width.value }))
  const label = useAnimatedStyle(() => ({ maxWidth: open.value * LABEL_MAX, marginLeft: open.value * gap, opacity: open.value }))
  const pop = useAnimatedStyle(() => ({ transform: [{ scale: scale.value }] }))
  return (
    <Animated.View style={[{ height: '100%' }, box]}>
      <Pressable testID={`tab-${item.key}`} accessibilityRole="tab" accessibilityLabel={item.label} accessibilityState={{ selected: on }} onPress={onPress}
                 style={{ flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', borderRadius: t.radius.pill }}>
        <Animated.View style={pop}>
          <Icon name={on ? item.iconActive : item.icon} size="lg" tone={on ? 'primary' : 'tertiary'} />
          {item.dot ? (
            <View style={{ position: 'absolute', top: -t.space.xxs, right: -t.space.xs, width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill,
                           backgroundColor: t.color.accent, borderWidth: t.stroke.thick, borderColor: on ? t.color.surfaceRaised : t.color.surfaceFloating }} />
          ) : null}
        </Animated.View>
        <Animated.View style={[{ overflow: 'hidden' }, label]}>
          <Text variant="smallStrong" numberOfLines={1}>{item.label}</Text>
        </Animated.View>
      </Pressable>
    </Animated.View>
  )
}

/** The app's tab bar: a floating dock with a sliding pill. */
export function FloatingTabBar({ items, active, onSelect }: { items: TabItem[]; active: string; onSelect: (key: string) => void }) {
  const t = useTheme()
  const g = glide(t)
  const pad = t.space.sm // the pill's inset from the dock's edge
  const insets = useSafeAreaInsets()
  const [inner, setInner] = useState(0) // the dock's width inside its padding
  const at = Math.max(0, items.findIndex((i) => i.key === active))
  const total = items.length - 1 + GROW
  const share = (i: number) => (inner * (i === at ? GROW : 1)) / total
  const left = useSharedValue(0)
  const width = useSharedValue(0)
  useEffect(() => {
    if (!inner) return
    const to = pad + (at * inner) / total
    // the first measurement places the pill without a slide; after that it glides
    left.value = width.value ? withTiming(to, g) : to
    width.value = width.value ? withTiming(share(at), g) : share(at)
  }, [at, inner]) // eslint-disable-line react-hooks/exhaustive-deps
  const pill = useAnimatedStyle(() => ({ left: left.value, width: width.value, opacity: width.value ? 1 : 0 }))
  return (
    <View pointerEvents="box-none" style={{ position: 'absolute', left: 0, right: 0, bottom: Math.max(insets.bottom + t.space.xs, t.space.lg), paddingHorizontal: t.space.md }}>
      <View accessibilityRole="tablist" onLayout={(e) => setInner(e.nativeEvent.layout.width - pad * 2)}
            style={{ height: t.size.tabBar, flexDirection: 'row', alignItems: 'center', padding: pad, borderRadius: t.radius.pill,
                     borderWidth: t.stroke.hairline, borderColor: t.color.border, shadowColor: t.color.shadow, ...t.shadow.floating }}>
        {/* glass: the page blurs behind a near-opaque tint, so the bar reads over any content */}
        <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: t.radius.pill, overflow: 'hidden' }]}>
          {/* Android: expo-blur draws no blur there, so the tint alone let text show through; a solid fill instead */}
          {glass ? <BlurView intensity={40} tint={t.scheme === 'dark' ? 'dark' : 'light'} style={StyleSheet.absoluteFill} /> : null}
          <View style={[StyleSheet.absoluteFill, { backgroundColor: glass ? t.color.surfaceFloating : t.color.surfaceFloatingOpaque }]} />
        </View>
        <Animated.View pointerEvents="none"
                       style={[{ position: 'absolute', top: pad, bottom: pad, borderRadius: t.radius.pill, backgroundColor: t.color.surfaceRaised,
                                 borderWidth: t.stroke.hairline, borderColor: t.color.border }, pill]} />
        {inner ? items.map((it, i) => (
          <Tab key={it.key} item={it} on={i === at} share={share(i)} onPress={() => i !== at && onSelect(it.key)} />
        )) : null}
      </View>
    </View>
  )
}
