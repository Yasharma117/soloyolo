import { useRef, type ComponentRef } from 'react'
import { View } from 'react-native'
import { GestureDetector, GestureStateManager, useLongPressGesture, useManualGesture, useSimultaneousGestures } from 'react-native-gesture-handler'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from 'react-native-reanimated'
import { scheduleOnRN } from 'react-native-worklets'
import { holdFinger, type MenuAnchor } from '../components/ActionMenu/ActionMenu'
import { Avatar } from '../components/Avatar/Avatar'
import { ReasonChips } from '../components/Chip/Chip'
import { NetworkIcon } from '../components/Icon/Icon'
import { ReviewStrip } from '../components/ReviewStrip/ReviewStrip'
import { Row } from '../components/Stack/Stack'
import { Surface } from '../components/Surface/Surface'
import { SwipeRow, useSwipeTap } from '../components/SwipeRow/SwipeRow'
import { Text } from '../components/Text/Text'
import type { FlyFrom } from '../components/Toast/Toast'
import { Press, ease } from '../motion'
import { useTheme } from '../theme'
import { PromiseSentence } from './PromiseSentence'
import { ago, type PromiseItem } from './types'

/** What they wrote, as a quiet pull quote. With `onPress` it's a link to that message in the chat (the Timeline). */
export function Quote({ text, onPress }: { text?: string | null; onPress?: () => void }) {
  const t = useTheme()
  if (!text) return null
  const quote = (
    <Row gap="sm" align="stretch">
      <View style={{ width: t.stroke.thick, borderRadius: t.radius.xs, backgroundColor: t.color.border }} />
      <Text variant="small" tone="secondary" numberOfLines={2} style={{ flex: 1 }}>“{text}”</Text>
    </Row>
  )
  if (!onPress) return quote
  // a no-op long press: a hold that the card's own hold gesture misses must not land as a tap on the quote
  return (
    <Press accessibilityRole="link" accessibilityHint="Opens the chat at this message" onPress={onPress} onLongPress={() => {}}
           pressedStyle={{ opacity: t.opacity.pressed }} pressScale={1}>
      {quote}
    </Press>
  )
}

/** Today's card. Swipe left: Done. Swipe right: Not needed. Tap: open the person. Long-press: every action (ActionMenu).
 *  The long-press passes where the card is on screen, so the menu can lift it in place (ActionMenu's `anchor`), and
 *  where its avatar is, for a Done picked from the menu.
 *  Done (swipe or `onSettle`) passes where the person's avatar is, so it can fly into the Undo toast (`FlyFrom`). */
export function PromiseCard({ item, onPress, onDone, onDismiss, onSettle, onLongPress, onQuotePress }: { item: PromiseItem; onPress?: () => void; onLongPress?: (at?: MenuAnchor, from?: FlyFrom) => void; onDone?: (from?: FlyFrom) => void; onDismiss?: () => void; onSettle?: (from?: FlyFrom) => void
  /** Tap the quote: open the chat at the message it came from. Pass it only when that message is in their chat. */
  onQuotePress?: () => void }) {
  const t = useTheme()
  const reduced = useReducedMotion()
  const swipe = useSwipeTap(onPress)
  const quoteTap = useSwipeTap(onQuotePress) // like the card's tap: a swipe that ends on the quote isn't a tap
  const box = useRef<ComponentRef<typeof Animated.View>>(null)
  const orb = useRef<ComponentRef<typeof View>>(null)
  // Where the avatar is, for the Done flight. Measured at the moment of Done; a card that can't be measured just
  // doesn't fly (the toast still shows).
  const where = (then: (from?: FlyFrom) => void) => {
    if (!orb.current) return then()
    const size = t.size.avatar.sm
    orb.current.measureInWindow((x, y, w, h) => then(w && h ? { x: x + w / 2, y: y + h / 2, size, name: item.name } : undefined))
  }
  const fly = (then?: (from?: FlyFrom) => void) => (then ? () => where(then) : undefined)
  // Hold: the card draws in by `gesture.holdShrink` points of its width over `motion.shrink`, then the menu opens
  // (its own Medium haptic). Measured before it shrinks, so the menu's lifted copy lands exactly over the card.
  const shrink = useSharedValue(1)
  const held = useAnimatedStyle(() => ({ transform: [{ scale: shrink.value }] }))
  const holding = useSharedValue(false)
  const opened = (at?: MenuAnchor, from?: FlyFrom) => {
    onLongPress?.(at, from)
    if (!reduced) shrink.value = withSpring(1, t.spring.press) // under the lifted copy, back to its size
    else shrink.value = 1
  }
  const longPress = (x: number, y: number) => {
    if (!onLongPress) return
    holding.value = true
    holdFinger.begin(x, y)
    where((from) => {
      if (!box.current) return opened(undefined, from)
      box.current.measureInWindow((bx, by, width, height) => {
        const at = width && height ? { x: bx, y: by, width, height } : undefined
        if (reduced || !at) return opened(at, from)
        shrink.value = withTiming((width - t.gesture.holdShrink) / width, { duration: t.motion.shrink, easing: ease.focus },
                                   // cut short only when the card unmounts mid-hold: no menu for a card that's gone
                                   (done) => { if (done) scheduleOnRN(opened, at, from) })
      })
    })
  }
  // The hold is recognised natively, not by a JS timer. On a busy JS thread (a slow phone, the CI emulator) the
  // press and the release can reach JS together, so Pressable's 350 ms timer lost to the release and the hold
  // opened the person like a tap. Once the hold activates, the gesture system cancels the card's press.
  const hold = useLongPressGesture({ minDuration: t.gesture.holdMs, enabled: !!onLongPress, runOnJS: true, onActivate: (e) => longPress(e.absoluteX, e.absoluteY) })
  // The same finger, followed after the hold so it can slide onto a menu row (holdFinger). It never activates, so it
  // takes nothing from the swipe, the scroll or the tap; it only listens while a hold is on.
  const fingerMove = holdFinger.move
  const fingerEnd = holdFinger.end
  const follow = useManualGesture({
    enabled: !!onLongPress,
    onTouchesMove: (e) => {
      'worklet'
      const f = e.allTouches[0]
      if (holding.value && f) scheduleOnRN(fingerMove, f.absoluteX, f.absoluteY)
    },
    onTouchesUp: (e) => {
      'worklet'
      if (holding.value) { holding.value = false; scheduleOnRN(fingerEnd, true) }
      GestureStateManager.fail(e.handlerTag)
    },
    onTouchesCancel: () => {
      'worklet'
      if (holding.value) { holding.value = false; scheduleOnRN(fingerEnd, false) }
    },
  })
  const gestures = useSimultaneousGestures(hold, follow)
  return (
    <Animated.View ref={box} collapsable={false} style={[{ marginHorizontal: t.layout.gutter, marginBottom: t.layout.cardGap }, held]}>
      <SwipeRow radius={t.radius.card} onDragStart={() => { swipe.dragStart(); quoteTap.dragStart() }}
                trailing={onDone ? { label: 'Done', icon: 'checkmark', tone: 'success', onAction: fly(onDone)! } : undefined}
                leading={onDismiss ? { label: 'Not needed', icon: 'close', tone: 'neutralAction', onAction: onDismiss } : undefined}>
        <GestureDetector gesture={gestures}>
        <View collapsable={false}>
        <Surface onPress={swipe.tap} style={{ gap: t.layout.stackGap }}>
          <Row gap="sm">
            <View ref={orb} collapsable={false}><Avatar name={item.name} size="sm" /></View>
            <Text variant="smallStrong" style={{ flexShrink: 1 }} numberOfLines={1}>{item.name}</Text>
            {item.networks?.[0] ? <NetworkIcon network={item.networks[0]} /> : null}
            <Text variant="caption" tone="tertiary" style={{ marginLeft: 'auto' }}>{ago(item.source_ts)}</Text>
          </Row>
          <PromiseSentence item={item} />
          <Quote text={item.source_text?.slice(0, 160)} onPress={quoteTap.tap} />
          <ReasonChips reasons={item.reasons} />
          {item.suggestion ? <ReviewStrip message={item.suggestion} actionLabel={onSettle ? 'Mark done' : undefined} onAction={fly(onSettle)} /> : null}
        </Surface>
        </View>
        </GestureDetector>
      </SwipeRow>
    </Animated.View>
  )
}
