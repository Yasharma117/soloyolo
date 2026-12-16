import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react'
import Animated, { withSpring, withTiming, type EntryAnimationsValues, type ExitAnimationsValues } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { ease, Press } from '../../motion'
import { layout, scale } from '../../tokens'
import { useTheme, type Theme } from '../../theme'
import { Text } from '../Text/Text'

type Toast = { text: string; undo?: () => unknown; id: number }
const Ctx = createContext<{ show: (text: string, undo?: () => unknown) => void }>({ show: () => {} })

/** `const toast = useToast(); toast.show('Marked done', undo)`. One at a time, gone after 4.5s. */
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
  const show = useCallback((text: string, undo?: () => unknown) => {
    if (timer.current) clearTimeout(timer.current)
    const id = Date.now()
    setToast({ text, undo, id })
    timer.current = setTimeout(() => setToast((x) => (x?.id === id ? null : x)), 4500)
  }, [])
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
          <Text variant="body" tone="inverse" style={{ flexShrink: 1 }}>{toast.text}</Text>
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
