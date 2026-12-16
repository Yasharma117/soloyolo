import * as Haptics from 'expo-haptics'
import { useEffect, useState, type ReactNode } from 'react'
import { Platform, Pressable, StyleSheet, View } from 'react-native'
import Animated, { FadeIn, Keyframe } from 'react-native-reanimated'
import { useSafeAreaFrame, useSafeAreaInsets } from 'react-native-safe-area-context'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Overlay } from '../Overlay/Overlay'
import { Text } from '../Text/Text'

export type MenuAction = {
  /** Verb first, at most three words: "Mark done", "Snooze a day". */
  label: string
  icon: IconName
  onPress: () => void
  /** Red, for the one action that destroys something. Not needed is not destructive. */
  danger?: boolean
}

/** Where the pressed thing is on screen (measureInWindow), so its lifted copy sits right over it. */
export type MenuAnchor = { x: number; y: number; width: number; height: number }

export type ActionMenuProps = {
  open: boolean
  onClose: () => void
  /** What was pressed, lifted above the menu so you can see what the actions apply to (Todoist's long-press). */
  preview?: ReactNode
  /** Actions in groups; a gap separates the groups. */
  groups: MenuAction[][]
  /** Where the pressed thing is. With it, `preview` is laid out full width at that height, exactly over the original
   *  (render it as it is on the page), and the actions open under it, or the pair moves up just enough to fit. Without
   *  it, both sit at the bottom near the thumb. */
  anchor?: MenuAnchor
}

// Grows from 95% like ConfirmDialog: it arrives, it doesn't explode. Only scale moves, never opacity: on an Android with
// animations off a layout animation can stop at its first frame, and a fade stopped there leaves the menu invisible over
// a scrim that eats every tap (the CI emulator's hold test saw the menu's window open with no menu in it). The scrim
// fades on its own, beside the menu rather than around it, so a stalled fade can only leave the scrim clear.
const arrive = (ms: number) => new Keyframe({ 0: { transform: [{ scale: 0.95 }] }, 100: { transform: [{ scale: 1 }] } }).duration(ms)

/**
 * What a long-press opens: the pressed thing lifted, and its actions under it, near the thumb. A light haptic on
 * open. Picking an action closes the menu first, so a sheet the action opens (ReasonSheet) doesn't stack on it.
 */
export function ActionMenu({ open, onClose, preview, groups, anchor }: ActionMenuProps) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const { height: screen } = useSafeAreaFrame()
  const [menuH, setMenuH] = useState(0)
  // lifted in place: the copy sits over the original; if the menu wouldn't fit under it, both move up just enough
  const gap = t.space.md
  const floor = screen - Math.max(insets.bottom, t.space.lg) - t.space.sm
  const guess = menuH || groups.reduce((h, g) => h + g.length * 52 + 6, 0)
  const ceiling = insets.top + t.space.sm
  // a preview taller than the room left above the actions is cut at the bottom, so the actions always stay on screen
  const room = Math.max(0, floor - ceiling - guess - gap)
  const shown = anchor ? Math.min(anchor.height, room) : 0
  const top = anchor ? Math.max(ceiling, Math.min(anchor.y, floor - guess - gap - shown)) : 0
  useEffect(() => {
    if (open && Platform.OS !== 'web') Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => {})
  }, [open])
  const list = (
    <Animated.View entering={arrive(t.motion.fast)} accessibilityViewIsModal accessibilityRole="menu" onAccessibilityEscape={onClose}
                   style={{ backgroundColor: t.color.surface, borderRadius: t.radius.xl, overflow: 'hidden', shadowColor: t.color.shadow, ...t.shadow.floating }}>
      {groups.map((g, gi) => (
        <View key={gi} style={{ borderTopWidth: gi ? 6 : 0, borderTopColor: t.color.surfaceRaised }}>
          {g.map((a, i) => (
            <Pressable key={a.label} accessibilityRole="menuitem" onPress={() => { onClose(); a.onPress() }}
                       style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: t.space.md, paddingHorizontal: t.space.lg, paddingVertical: t.space.md + 2,
                                                  backgroundColor: pressed ? t.color.surfaceRaised : 'transparent',
                                                  borderTopWidth: i ? StyleSheet.hairlineWidth : 0, borderTopColor: t.color.border })}>
              <Icon name={a.icon} size="lg" tone={a.danger ? 'danger' : 'primary'} />
              <Text variant="body" tone={a.danger ? 'danger' : 'primary'} style={{ fontSize: 16 }}>{a.label}</Text>
            </Pressable>
          ))}
        </View>
      ))}
    </Animated.View>
  )
  // tap outside to close; hidden from accessibility, since every action is in the menu
  const scrim = (
    <Animated.View entering={FadeIn.duration(t.motion.fast)} style={[StyleSheet.absoluteFill, { backgroundColor: t.color.scrim }]}>
      <Pressable accessible={false} importantForAccessibility="no" style={{ flex: 1 }} onPress={onClose} />
    </Animated.View>
  )
  return (
    <Overlay open={open} onClose={onClose}>
      {open ? (
        anchor ? (
          <View style={{ flex: 1 }}>
            {scrim}
            {preview ? <View pointerEvents="none" style={{ position: 'absolute', top, left: 0, right: 0, height: shown, overflow: 'hidden' }}>{preview}</View> : null}
            <View onLayout={(e) => setMenuH(e.nativeEvent.layout.height)}
                  style={{ position: 'absolute', top: top + shown + gap, left: t.space.lg, right: t.space.lg }}>
              {list}
            </View>
          </View>
        ) : (
          <View style={{ flex: 1, justifyContent: 'flex-end', gap: t.space.md,
                         paddingHorizontal: t.space.lg, paddingBottom: Math.max(insets.bottom, t.space.lg) + t.space.sm }}>
            {scrim}
            {preview ? <Animated.View entering={arrive(t.motion.base)} pointerEvents="none" style={{ maxHeight: room, overflow: 'hidden' }}>{preview}</Animated.View> : null}
            {list}
          </View>
        )
      ) : null}
    </Overlay>
  )
}
