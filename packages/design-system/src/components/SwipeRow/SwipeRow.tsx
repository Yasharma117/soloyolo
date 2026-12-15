// Swipe a row or card for an action, as Mail and HEY do. Left reveals the trailing action
// (Done), right reveals the leading one (Not needed). A light haptic confirms it on phones.
import * as Haptics from 'expo-haptics'
import { useRef, useState, type ReactNode } from 'react'
import { Platform, View } from 'react-native'
import Swipeable, { SwipeDirection } from 'react-native-gesture-handler/ReanimatedSwipeable'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Text } from '../Text/Text'

export type SwipeAction = { label: string; icon: IconName; tone: 'success' | 'later' | 'neutralAction'; onAction: () => void }

// The panel sits behind the row all the time. Its icon and label are drawn only while the row is being swiped,
// so a closed row holds no hidden "Done" or "Undo" that a screen reader or a test could find and tap: a tap there
// lands on the row, does nothing, and the real Undo (the toast's) never runs.
function Panel({ action, side, radius, shown }: { action: SwipeAction; side: 'left' | 'right'; radius: number; shown: boolean }) {
  const t = useTheme()
  return (
    <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants"
          style={{ flex: 1, minWidth: 104, justifyContent: 'center', backgroundColor: t.color[action.tone], borderRadius: radius,
                   margin: radius ? 3 : 0, alignItems: side === 'left' ? 'flex-start' : 'flex-end' }}>
      {shown ? (
        <View style={{ width: 104, alignItems: 'center', gap: 4 }}>
          <Icon name={action.icon} size="xl" tone="onColor" />
          <Text variant="small" tone="onColor" style={{ fontWeight: '600' }}>{action.label}</Text>
        </View>
      ) : null}
    </View>
  )
}

/** `onDragStart` lets a tappable child ignore the tap a mouse swipe ends with (web): see `useSwipeTap`. */
export function SwipeRow({ children, trailing, leading, radius = 0, onDragStart }: { children: ReactNode; trailing?: SwipeAction; leading?: SwipeAction; radius?: number; onDragStart?: () => void }) {
  const act = (a?: SwipeAction) => {
    if (!a) return
    if (Platform.OS !== 'web') Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {})
    a.onAction()
  }
  const [shown, setShown] = useState(false)
  const start = () => { setShown(true); onDragStart?.() }
  return (
    <Swipeable friction={1} overshootFriction={8} rightThreshold={75} leftThreshold={75} containerStyle={{ borderRadius: radius }}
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
  const last = useRef(0)
  return {
    dragStart: () => { last.current = Date.now() },
    tap: onPress ? () => { if (Date.now() - last.current > 400) onPress() } : undefined,
  }
}
