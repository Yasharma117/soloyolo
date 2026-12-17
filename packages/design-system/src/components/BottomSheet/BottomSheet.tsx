import { useEffect, useRef, useState, type ReactNode } from 'react'
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native'
import { GestureDetector, GestureHandlerRootView, usePanGesture } from 'react-native-gesture-handler'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from 'react-native-reanimated'
import { useSafeAreaFrame, useSafeAreaInsets } from 'react-native-safe-area-context'
import { scheduleOnRN } from 'react-native-worklets'
import { ease } from '../../motion'
import { useTheme } from '../../theme'
import { IconButton } from '../Button/Button'
import { Overlay } from '../Overlay/Overlay'
import { Text } from '../Text/Text'

export type BottomSheetProps = {
  open: boolean
  onClose: () => void
  /** Verb first, at most four words: "Snooze until", "Why this is here". */
  title: string
  subtitle?: string
  children?: ReactNode
  /** The sheet's one action, usually a primary Button. Stays put while the body scrolls. */
  footer?: ReactNode
}

/**
 * For secondary choices and pickers that shouldn't take a whole screen. Closes on the X, a tap on the scrim, the
 * Android back button (Esc on the web), or a flick down on its grabber and header: past `gesture.sheetFraction` of its
 * height, or faster than `gesture.sheetVelocity`, it carries on down on `spring.dismiss` at the finger's speed; short
 * of that it springs back on `spring.settle`. Whichever way it closes, it slides out rather than vanishing.
 * Never taller than 88% of the screen: longer content scrolls, the footer stays. Only the grabber and header drag,
 * so the body scrolls as it always did. With reduced motion it follows the finger but never animates.
 */
export function BottomSheet({ open, onClose, title, subtitle, children, footer }: BottomSheetProps) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const { height } = useSafeAreaFrame()
  const reduced = useReducedMotion()
  const bottom = Math.max(insets.bottom, t.space.lg) + t.space.sm
  // The layer stays up past `open` going false, so the sheet can slide out before it goes.
  const [shown, setShown] = useState(open)
  if (open && !shown) setShown(true)
  const wantOpen = useRef(open)
  const want = useSharedValue(open) // the same, for the drag's worklets
  useEffect(() => { wantOpen.current = open; want.value = open }, [open, want])
  const y = useSharedValue(reduced ? 0 : height) // how far down the sheet sits: 0 is fully up
  const h = useSharedValue(height) // its height once laid out; the screen's until then
  const flung = useSharedValue(false) // a flick is already carrying it out

  useEffect(() => {
    if (open) {
      flung.value = false
      // rises from wherever it is: below the screen, or partway out if it is reopened while leaving
      y.value = reduced ? 0 : withTiming(0, { duration: t.motion.slow, easing: ease.settle })
      return
    }
    if (!shown || flung.value) return // nothing up, or the flick's own spring ends it
    if (reduced) { y.value = h.value; setShown(false); return }
    y.value = withTiming(h.value, { duration: t.motion.base, easing: ease.exit }, (done) => { if (done) scheduleOnRN(setShown, false) })
  }, [open, shown, reduced, y, h, flung, t.motion.slow, t.motion.base])

  // The flick has carried it out: take the layer down, unless the screen kept the sheet open, then bring it back.
  const landed = () => {
    if (!wantOpen.current) { setShown(false); return }
    flung.value = false
    y.value = reduced ? 0 : withSpring(0, t.spring.settle)
  }

  // plain numbers for the worklets below, so they don't carry the whole theme to the UI thread
  const { sheetFraction, sheetVelocity } = t.gesture
  const { settle, dismiss } = t.spring
  const drag = usePanGesture({
    activeOffsetY: t.space.sm, // only a pull down starts it, so a tap on Close stays a tap
    onUpdate: (e) => {
      'worklet'
      y.value = Math.max(0, e.translationY)
    },
    onDeactivate: (e) => {
      'worklet'
      // A drag that caught the sheet on its way out (the screen had already closed it) can only let it go on out:
      // springing back would leave it up with nothing left to close it.
      const closing = !want.value
      const away = closing || y.value > h.value * sheetFraction || e.velocityY > sheetVelocity
      if (!away) {
        y.value = reduced ? 0 : withSpring(0, { ...settle, velocity: e.velocityY })
        return
      }
      flung.value = true
      if (!closing) scheduleOnRN(onClose)
      if (reduced) { y.value = h.value; scheduleOnRN(landed); return }
      y.value = withSpring(h.value, { ...dismiss, velocity: e.velocityY }, (done) => { if (done) scheduleOnRN(landed) })
    },
  })

  const sheet = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }))
  // The scrim thins as the sheet goes down, so a drag shows what's behind it.
  const scrim = useAnimatedStyle(() => ({ opacity: h.value > 0 ? 1 - Math.min(1, y.value / h.value) : 1 }))

  return (
    <Overlay open={shown} onClose={onClose}>
      {shown ? (
        // A Modal is its own window on Android, so the drag needs a gesture root inside it.
        <GestureHandlerRootView style={{ flex: 1 }}>
          <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1, justifyContent: 'flex-end' }}>
            <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: t.color.scrim }, scrim]}>
              {/* tap outside to close; the sheet's own X is the labelled Close */}
              <Pressable accessible={false} importantForAccessibility="no" style={{ flex: 1 }} onPress={onClose} />
            </Animated.View>
            <Animated.View accessibilityViewIsModal onLayout={(e) => { h.value = e.nativeEvent.layout.height }}
                           style={[{ maxHeight: height * 0.88, backgroundColor: t.color.background,
                                     borderTopLeftRadius: t.radius.card, borderTopRightRadius: t.radius.card }, sheet]}>
              <GestureDetector gesture={drag}>
                <View collapsable={false}>
                  <View style={{ alignSelf: 'center', width: t.size.grabber.width, height: t.size.grabber.height, borderRadius: t.radius.pill,
                                 backgroundColor: t.color.border, marginTop: t.space.sm }} />
                  <View style={{ flexDirection: 'row', alignItems: 'flex-start', gap: t.space.md, paddingHorizontal: t.layout.cardPadding,
                                 paddingTop: t.space.md, paddingBottom: t.space.lg }}>
                    <View style={{ flex: 1, gap: t.layout.tight }}>
                      <Text variant="headingSmall" accessibilityRole="header">{title}</Text>
                      {subtitle ? <Text variant="body" tone="secondary">{subtitle}</Text> : null}
                    </View>
                    <IconButton icon="close" label="Close" onPress={onClose} />
                  </View>
                </View>
              </GestureDetector>
              {children ? (
                <ScrollView showsVerticalScrollIndicator={false} style={{ flexShrink: 1 }} contentContainerStyle={{ paddingHorizontal: t.layout.cardPadding, paddingBottom: footer ? t.space.lg : bottom, gap: t.space.lg }}
                            keyboardShouldPersistTaps="handled" bounces={false}>
                  {children}
                </ScrollView>
              ) : null}
              {footer ? (
                <View style={{ paddingHorizontal: t.layout.cardPadding, paddingTop: t.space.md, paddingBottom: bottom, gap: t.space.sm,
                               borderTopWidth: t.stroke.hairline, borderTopColor: t.color.border }}>
                  {footer}
                </View>
              ) : null}
            </Animated.View>
          </KeyboardAvoidingView>
        </GestureHandlerRootView>
      ) : null}
    </Overlay>
  )
}
