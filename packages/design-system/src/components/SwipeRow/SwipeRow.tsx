// Swipe a row or card for an action, as Mail and HEY do. Left reveals the trailing action
// (Done), right reveals the leading one (Not needed). The action's icon grows with the drag and pops, with one tick,
// at the moment letting go would commit it (iOS swipe-to-reply), so you know before you let go.
import { useRef, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Swipeable, { SwipeDirection } from 'react-native-gesture-handler/ReanimatedSwipeable'
import Animated, { Extrapolation, interpolate, useAnimatedReaction, useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withSpring, withTiming, type SharedValue } from 'react-native-reanimated'
import { scheduleOnRN } from 'react-native-worklets'
import { ease, haptic } from '../../motion'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Text } from '../Text/Text'

export type SwipeAction = { label: string; icon: IconName; tone: 'success' | 'later' | 'neutralAction'; onAction: () => void }

const PANEL = 104 // the revealed panel's width: room for "Not needed" under its icon

// The panel sits behind the row all the time. Its icon and label are drawn only while the row is being swiped,
// so a closed row holds no hidden "Done" or "Undo" that a screen reader or a test could find and tap: a tap there
// lands on the row, does nothing, and the real Undo (the toast's) never runs.
function Panel({ action, side, radius, shown, x }: { action: SwipeAction; side: 'left' | 'right'; radius: number; shown: boolean; x: SharedValue<number> }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const commit = t.gesture.swipeCommit
  const from = t.scale.swipeIconFrom
  const peak = t.scale.swipeIconPeak
  const back = t.spring.pop
  const lift = { duration: t.motion.press, easing: ease.out }
  const dir = side === 'left' ? 1 : -1 // the left panel shows while the row moves right (x > 0), the right one while it moves left
  const pop = useSharedValue(1)
  const tick = haptic.tick
  // One tick when the drag crosses the commit line, and the icon pops 1 -> 1.1 -> 1. Going back under is silent;
  // crossing again ticks again. Releasing never buzzes: the tick already said it.
  useAnimatedReaction(
    () => x.value * dir >= commit,
    (past, was) => {
      if (!past || was === null || was) return
      scheduleOnRN(tick)
      if (!reduced) pop.value = withSequence(withTiming(peak, lift), withSpring(1, back))
    },
  )
  const icon = useAnimatedStyle(() => ({
    transform: [{ scale: reduced ? 1 : interpolate(x.value * dir, [0, commit], [from, 1], Extrapolation.CLAMP) * pop.value }],
  }))
  // Behind a rounded card the panel is inset, so its colour never shows around the card's corners.
  return (
    <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants"
          style={{ flex: 1, minWidth: PANEL, justifyContent: 'center', backgroundColor: t.color[action.tone], borderRadius: radius,
                   margin: radius ? t.space.xs : 0, alignItems: side === 'left' ? 'flex-start' : 'flex-end' }}>
      {shown ? (
        <View style={{ width: PANEL, alignItems: 'center', gap: t.space.xs }}>
          <Animated.View style={icon}><Icon name={action.icon} size="xl" tone="onColor" /></Animated.View>
          <Text variant="smallStrong" tone="onColor">{action.label}</Text>
        </View>
      ) : null}
    </View>
  )
}

/** `onDragStart` lets a tappable child ignore the tap a mouse swipe ends with (web): see `useSwipeTap`. */
export function SwipeRow({ children, trailing, leading, radius = 0, onDragStart }: { children: ReactNode; trailing?: SwipeAction; leading?: SwipeAction; radius?: number; onDragStart?: () => void }) {
  const t = useTheme()
  const [shown, setShown] = useState(false)
  const start = () => { setShown(true); onDragStart?.() }
  // A release short of the line settles back without bounce (spring.settle, about 280 ms); the tick at the line was
  // the gesture's one haptic, so the action itself runs silently.
  return (
    <Swipeable friction={1} overshootFriction={8} rightThreshold={t.gesture.swipeCommit} leftThreshold={t.gesture.swipeCommit} containerStyle={{ borderRadius: radius }}
               animationOptions={t.spring.settle}
               renderRightActions={trailing ? (_p, x) => <Panel action={trailing} side="right" radius={radius} shown={shown} x={x} /> : undefined}
               renderLeftActions={leading ? (_p, x) => <Panel action={leading} side="left" radius={radius} shown={shown} x={x} /> : undefined}
               onSwipeableOpenStartDrag={start} onSwipeableCloseStartDrag={onDragStart} onSwipeableClose={() => setShown(false)}
               onSwipeableOpen={(d) => (d === SwipeDirection.LEFT ? trailing : leading)?.onAction()}>
      {children}
    </Swipeable>
  )
}

/** A tap handler that skips the click which ends a swipe. Pass `dragStart` to SwipeRow and `tap` to the child. */
export function useSwipeTap(onPress?: () => void) {
  const t = useTheme()
  const last = useRef(0)
  return {
    dragStart: () => { last.current = Date.now() },
    tap: onPress ? () => { if (Date.now() - last.current > t.motion.slow) onPress() } : undefined,
  }
}
