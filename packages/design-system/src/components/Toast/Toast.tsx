import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated, { useReducedMotion, withSpring, withTiming, type EntryAnimationsValues, type ExitAnimationsValues } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ease, haptic, Press } from '../../motion'
import { layout, scale } from '../../tokens'
import { useTheme, type Theme } from '../../theme'
import { Text } from '../Text/Text'
import { Flight, Seated, type FlyFrom } from './Flight'

export type { FlyFrom } from './Flight'

type ShowOptions = { from?: FlyFrom }
type Toast = { text: string; undo?: () => unknown; id: number; from?: FlyFrom }
const Ctx = createContext<{ show: (text: string, undo?: () => unknown, opts?: ShowOptions) => void }>({ show: () => {} })

/**
 * `const toast = useToast(); toast.show('Marked done', undo)`. One at a time. It stays `motion.toastUndo` (5 s) when it
 * offers Undo, so there is time to press it, and `motion.toast` (3 s) when it doesn't.
 *
 * For Done, pass where the person's avatar is: `toast.show('Marked done', undo, { from })`. The avatar flies on an arc
 * into the toast's leading slot, lands with the Success haptic (the only place Done buzzes), and stays there, so the
 * toast shows whose promise it was. With reduced motion it is simply there.
 */
export const useToast = () => useContext(Ctx)

/** The orb in the toast's leading slot: the size that keeps the toast about as tall as a line of text. */
const SLOT = 'sm' as const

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
  const reduced = useReducedMotion()
  const [toast, setToast] = useState<Toast | null>(null)
  // the toast whose avatar is in its slot: by flight (squashes on landing) or, with reduced motion, at once
  const [seated, setSeated] = useState<{ id: number; flew: boolean } | null>(null)
  // the slot's centre, in the coordinates the toast and the flight overlay share (their parent's)
  const [slotAt, setSlotAt] = useState<{ id: number; x: number; y: number } | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const fallback = useRef<ReturnType<typeof setTimeout> | null>(null)
  const landed = useRef<number | null>(null)
  const seq = useRef(0) // toast ids: two shows in one millisecond still get their own
  const land = useCallback((id: number, flew: boolean) => {
    if (landed.current === id) return // the flight and its fallback both report: only the first counts
    landed.current = id
    if (fallback.current) clearTimeout(fallback.current)
    haptic.success() // Done lands: the one Success buzz for it
    setSeated({ id, flew })
  }, [])
  const show = useCallback((text: string, undo?: () => unknown, opts?: ShowOptions) => {
    if (timer.current) clearTimeout(timer.current)
    if (fallback.current) clearTimeout(fallback.current)
    const id = ++seq.current
    const from = opts?.from
    setToast({ text, undo, id, from })
    setSlotAt(null)
    setSeated(null)
    if (from && reduced) land(id, false)
    // if a flight never reports its landing (its view never laid out), seat the avatar anyway, so the toast still
    // shows whose promise it was
    else if (from) fallback.current = setTimeout(() => land(id, false), t.motion.flight + t.motion.slow)
    timer.current = setTimeout(() => setToast((x) => (x?.id === id ? null : x)), undo ? t.motion.toastUndo : t.motion.toast)
  }, [reduced, land, t.motion.flight, t.motion.slow, t.motion.toastUndo, t.motion.toast])
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current)
    if (fallback.current) clearTimeout(fallback.current)
  }, [])
  const slotPx = t.size.avatar[SLOT]
  const sat = toast && seated?.id === toast.id ? seated : null
  const label = toast ? <Text variant="body" tone="inverse" style={{ flexShrink: 1 }}>{toast.text}</Text> : null
  return (
    <Ctx.Provider value={{ show }}>
      {children}
      {toast && (
        <Animated.View key={toast.id} entering={arrive(t.space.lg, t.spring.settle)} exiting={leave(t.space.lg, t.motion.base)}
                       pointerEvents="box-none"
                       onLayout={toast.from ? (e) => {
                         // the slot is the first thing inside the padding, centred on the row; layout ignores the
                         // arriving rise, so the flight aims where the toast comes to rest
                         const { x, y, height } = e.nativeEvent.layout
                         const id = toast.id
                         setSlotAt({ id, x: x + t.space.lg + slotPx / 2, y: y + height / 2 })
                       } : undefined}
                       style={{ position: 'absolute', left: t.layout.gutter, right: t.layout.gutter, bottom: Math.max(insets.bottom, t.space.md) + offset,
                                flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: t.space.md,
                                paddingHorizontal: t.space.lg, paddingVertical: t.space.md, borderRadius: t.radius.lg,
                                backgroundColor: t.color.inverse, shadowColor: t.color.shadow, ...t.shadow.floating }}>
          {toast.from ? (
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm, flexShrink: 1 }}>
              <View style={{ width: slotPx, height: slotPx }}>
                {sat ? <Seated name={toast.from.name} size={SLOT} landing={sat.flew} /> : null}
              </View>
              {label}
            </View>
          ) : label}
          {toast.undo && (
            <Press accessibilityRole="button" hitSlop={t.space.md} onPress={() => {
              // an Undo pressed before the avatar lands: no Success buzz after it from the landing's fallback
              if (fallback.current) clearTimeout(fallback.current)
              const u = toast.undo!; setToast(null); u()
            }}>
              <Text variant="bodyStrong" style={{ color: t.color.accent }}>Undo</Text>
            </Press>
          )}
        </Animated.View>
      )}
      {toast?.from && !sat && !reduced ? (
        <Flight key={toast.id} from={toast.from} slot={SLOT} to={slotAt?.id === toast.id ? slotAt : null}
                onLand={() => land(toast.id, true)} />
      ) : null}
    </Ctx.Provider>
  )
}
