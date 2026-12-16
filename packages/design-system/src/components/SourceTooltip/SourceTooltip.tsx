// The words a promise came from, shown where you touched: a small card that grows from the touch point
// (scale.tooltipFrom to 1 on spring.pop) and goes on any touch outside it, a scroll's first touch included.
import { useEffect } from 'react'
import { Pressable, View } from 'react-native'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring } from 'react-native-reanimated'
import { useSafeAreaFrame } from 'react-native-safe-area-context'
import { useTheme } from '../../theme'
import { Overlay } from '../Overlay/Overlay'
import { Text } from '../Text/Text'

/** Where the finger came down, in window coordinates (a press event's pageX / pageY). */
export type TouchPoint = { x: number; y: number }

export type SourceTooltipProps = {
  /** The quote, as the person wrote it. Nothing shows without one. */
  quote?: string | null
  /** Where it grows from. Unset means closed. */
  at: TouchPoint | null
  onClose: () => void
  /** Who said it and when, under the quote: "Rohan, 2d ago". */
  caption?: string
}

export function SourceTooltip({ quote, at, onClose, caption }: SourceTooltipProps) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const { width, height } = useSafeAreaFrame()
  const s = useSharedValue(1)
  const open = !!at && !!quote
  useEffect(() => {
    if (!open || reduced) return
    s.value = t.scale.tooltipFrom
    s.value = withSpring(1, t.spring.pop)
  }, [open, at, reduced, s, t.scale.tooltipFrom, t.spring.pop])
  // It grows from the touch: the transform's origin is the touch point, in the card's own coordinates.
  const above = !!at && at.y > height / 2
  const gap = t.space.sm
  const ox = at ? Math.min(Math.max(at.x - t.layout.gutter, 0), width - t.layout.gutter - t.layout.gutter) : 0
  const grow = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }))
  if (!open || !at) return null
  return (
    <Overlay open onClose={onClose}>
      {/* any touch outside closes it at once, so a scroll that starts there closes it too */}
      <Pressable accessible={false} style={{ flex: 1 }} onPressIn={onClose}>
        <Animated.View accessible accessibilityLabel={caption ? `“${quote}” ${caption}` : `“${quote}”`} accessibilityLiveRegion="polite"
                       onAccessibilityEscape={onClose}
                       style={[{ position: 'absolute', left: t.layout.gutter, right: t.layout.gutter,
                                 ...(above ? { bottom: height - at.y + gap } : { top: at.y + gap }),
                                 transformOrigin: [ox, above ? '100%' : '0%', 0],
                                 backgroundColor: t.color.surface, borderRadius: t.radius.lg, borderWidth: t.stroke.hairline, borderColor: t.color.border,
                                 flexDirection: 'row', gap: t.space.sm, padding: t.space.lg, shadowColor: t.color.shadow, ...t.shadow.floating }, grow]}>
          {/* the same quote rule as a card's Quote; who said it sits under the words, on their edge */}
          <View style={{ width: t.stroke.thick, borderRadius: t.radius.xs, backgroundColor: t.color.border }} />
          <View style={{ flex: 1, gap: t.layout.tight }}>
            <Text variant="body">“{quote}”</Text>
            {caption ? <Text variant="caption" tone="tertiary">{caption}</Text> : null}
          </View>
        </Animated.View>
      </Pressable>
    </Overlay>
  )
}
