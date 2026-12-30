import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated, { useReducedMotion, withSpring, withTiming, type EntryAnimationsValues, type ExitAnimationsValues } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ease, haptic, Press } from '../../motion'
import { layout, scale } from '../../tokens'
import { useTheme, type Theme } from '../../theme'
import { Icon } from '../Icon/Icon'
import { RollingNumber } from '../RollingNumber/RollingNumber'
import { Text } from '../Text/Text'

type ShowOptions = { kept?: number }
type Toast = { text: string; undo?: () => unknown; id: number; kept?: number }
const Ctx = createContext<{ show: (text: string, undo?: () => unknown, opts?: ShowOptions) => void }>({ show: () => {} })

/**
 * `const toast = useToast(); toast.show('Marked done', undo)`. One at a time. It stays `motion.toastUndo` (5 s) when it
 * offers Undo, so there is time to press it, and `motion.toast` (3 s) when it doesn't.
 *
 * Keeping a promise is the moment soloyolo rewards. For it, pass how many you have kept this week, this one included:
 * `toast.show('Kept', undo, { kept: 4 })`. The toast leads with a check that pops, says "Kept", and the week's count
 * rolls up by one ("3" to "4 this week") with the one Success haptic in the app. Nothing else buzzes Success, so it
 * keeps meaning something. With reduced motion the check and the count are simply there.
 */
export const useToast = () => useContext(Ctx)

// It springs up into place, moving and growing but never fading in: on an Android with animations off a layout
// animation can stop at its first frame, and a toast that starts transparent would never show. Leaving may fade.
const arrive = (distance: number, settle: Theme['spring']['settle']) => (values: EntryAnimationsValues) => {
  'worklet'
  void values
  return {
    initialValues: { transform: [{ translateY: distance }, { scale: scale.toastFrom }] },
    animations: { transform: [{ translateY: withSpring(0, settle) }, { scale: withSpring(1, settle) }] },
  }
}

const leave = (distance: number, duration: number) => (values: ExitAnimationsValues) => {
  'worklet'
  void values
  const out = { duration, easing: ease.exit }
  return {
    initialValues: { opacity: 1, transform: [{ translateY: 0 }] },
    animations: { opacity: withTiming(0, out), transform: [{ translateY: withTiming(distance, out) }] },
  }
}

export function ToastProvider({ children, offset = layout.toastOffset }: { children: ReactNode; offset?: number }) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const [toast, setToast] = useState<Toast | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const show = useCallback((text: string, undo?: () => unknown, opts?: ShowOptions) => {
    if (timer.current) clearTimeout(timer.current)
    const id = Date.now()
    setToast({ text, undo, id, kept: opts?.kept })
    if (opts?.kept !== undefined) haptic.success() // a promise kept: the one Success buzz
    timer.current = setTimeout(() => setToast((x) => (x?.id === id ? null : x)), undo ? t.motion.toastUndo : t.motion.toast)
  }, [t.motion.toastUndo, t.motion.toast])
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])
  return (
    <Ctx.Provider value={{ show }}>
      {children}
      {toast && (
        <Animated.View key={toast.id} entering={arrive(t.space.lg, t.spring.settle)} exiting={leave(t.space.lg, t.motion.base)}
                       pointerEvents="box-none"
                       style={{ position: 'absolute', left: t.layout.gutter, right: t.layout.gutter, bottom: Math.max(insets.bottom, t.space.md) + offset,
                                flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: t.space.md,
                                paddingHorizontal: t.space.lg, paddingVertical: t.space.md, borderRadius: t.radius.lg,
                                backgroundColor: t.color.inverse, shadowColor: t.color.shadow, ...t.shadow.floating }}>
          {toast.kept !== undefined ? <Kept text={toast.text} count={toast.kept} /> : <Text variant="body" tone="inverse" style={{ flexShrink: 1 }}>{toast.text}</Text>}
          {toast.undo && (
            <Press accessibilityRole="button" hitSlop={10} onPress={() => { const u = toast.undo!; setToast(null); u() }}>
              <Text variant="bodyStrong" style={{ color: t.color.accent }}>Undo</Text>
            </Press>
          )}
        </Animated.View>
      )}
    </Ctx.Provider>
  )
}

// The check pops in from `scale.popFrom` on `spring.pop`, overshooting a little, never fading: a frame that
// stalls still shows the check.
const pop = (spring: Theme['spring']['pop']) => (values: EntryAnimationsValues) => {
  'worklet'
  void values
  return {
    initialValues: { transform: [{ scale: scale.popFrom }] },
    animations: { transform: [{ scale: withSpring(1, spring) }] },
  }
}

/** "✓ Kept · 4 this week": the week's count shows the one before, then rolls up to include this promise. */
function Kept({ text, count }: { text: string; count: number }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const [shown, setShown] = useState(reduced ? count : Math.max(0, count - 1))
  // after the toast has risen, so the roll is seen, not hidden under the arrival
  useEffect(() => {
    if (shown === count) return
    const id = setTimeout(() => setShown(count), t.motion.base)
    return () => clearTimeout(id)
  }, [count, shown, t.motion.base])
  const dot = t.size.avatar.sm
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm, flexShrink: 1 }}>
      <Animated.View entering={reduced ? undefined : pop(t.spring.pop)}
                     style={{ width: dot, height: dot, borderRadius: t.radius.pill, backgroundColor: t.color.success, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name="checkmark" size="sm" tone="inverse" />
      </Animated.View>
      <Text variant="bodyStrong" tone="inverse">{text}</Text>
      <RollingNumber value={shown} before="· " after=" this week" tone="inverse" />
    </View>
  )
}
