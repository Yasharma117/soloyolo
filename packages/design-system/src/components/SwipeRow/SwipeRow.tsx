// Swipe a row or card for an action, as Mail and HEY do. Left reveals the trailing action
// (Done), right reveals the leading one (Not needed). A tick confirms it on phones.
import { useRef, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Swipeable, { SwipeDirection } from 'react-native-gesture-handler/ReanimatedSwipeable'
import { haptic } from '../../motion'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Text } from '../Text/Text'

export type SwipeAction = { label: string; icon: IconName; tone: 'success' | 'later' | 'neutralAction'; onAction: () => void }

const PANEL = 104 // the revealed panel's width: room for "Not needed" under its icon

// The panel sits behind the row all the time. Its icon and label are drawn only while the row is being swiped,
// so a closed row holds no hidden "Done" or "Undo" that a screen reader or a test could find and tap: a tap there
// lands on the row, does nothing, and the real Undo (the toast's) never runs.
function Panel({ action, side, radius, shown }: { action: SwipeAction; side: 'left' | 'right'; radius: number; shown: boolean }) {
  const t = useTheme()
  // Behind a rounded card the panel is inset, so its colour never shows around the card's corners.
  return (
    <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants"
          style={{ flex: 1, minWidth: PANEL, justifyContent: 'center', backgroundColor: t.color[action.tone], borderRadius: radius,
                   margin: radius ? t.space.xs : 0, alignItems: side === 'left' ? 'flex-start' : 'flex-end' }}>
      {shown ? (
        <View style={{ width: PANEL, alignItems: 'center', gap: t.space.xs }}>
          <Icon name={action.icon} size="xl" tone="onColor" />
          <Text variant="smallStrong" tone="onColor">{action.label}</Text>
        </View>
      ) : null}
    </View>
  )
}

/** `onDragStart` lets a tappable child ignore the tap a mouse swipe ends with (web): see `useSwipeTap`. */
export function SwipeRow({ children, trailing, leading, radius = 0, onDragStart }: { children: ReactNode; trailing?: SwipeAction; leading?: SwipeAction; radius?: number; onDragStart?: () => void }) {
  const t = useTheme()
  const act = (a?: SwipeAction) => {
    if (!a) return
    haptic.tick()
    a.onAction()
  }
  const [shown, setShown] = useState(false)
  const start = () => { setShown(true); onDragStart?.() }
  return (
    <Swipeable friction={1} overshootFriction={8} rightThreshold={t.gesture.swipeCommit} leftThreshold={t.gesture.swipeCommit} containerStyle={{ borderRadius: radius }}
               renderRightActions={trailing ? () => <Panel action={trailing} side="right" radius={radius} shown={shown} /> : undefined}
               renderLeftActions={leading ? () => <Panel action={leading} side="left" radius={radius} shown={shown} /> : undefined}
               onSwipeableOpenStartDrag={start} onSwipeableCloseStartDrag={onDragStart} onSwipeableClose={() => setShown(false)}
               onSwipeableOpen={(d) => act(d === SwipeDirection.LEFT ? trailing : leading)}>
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
