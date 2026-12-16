import type { ReactNode } from 'react'
import { Pressable, StyleSheet, View } from 'react-native'
import Animated, { FadeIn, Keyframe } from 'react-native-reanimated'
import { useTheme } from '../../theme'
import { Button } from '../Button/Button'
import { Overlay } from '../Overlay/Overlay'
import { Text } from '../Text/Text'

export type ConfirmDialogProps = {
  open: boolean
  /** Verb + object; a question only when it destroys something: "Unlink WhatsApp?" */
  title: string
  /** What happens, then the consequence: "soloyolo stops reading your chats. Promises already found stay." */
  body: string
  /** Repeat the object: "Unlink WhatsApp", never "Yes" or "Confirm". */
  confirmLabel: string
  /** For a choice between two ways on, not a yes or no: names the other way ("Still on"). A tap outside picks it too. */
  cancelLabel?: string
  destructive?: boolean
  onConfirm: () => void
  onCancel: () => void
  /** Optional, between the body and the buttons: a field the choice can carry ("Still catch these words"). */
  children?: ReactNode
}

// Grows from 95%, not from nothing: a dialog should arrive, not explode. Only scale moves, never opacity: on an Android
// with animations off a layout animation can stop at its first frame, and a fade stopped there leaves the dialog
// invisible over a scrim that eats every tap. The scrim fades on its own, beside the dialog rather than around it.
const arrive = (ms: number, from: number) =>
  new Keyframe({ 0: { transform: [{ scale: from }] }, 100: { transform: [{ scale: 1 }] } }).duration(ms)

export function ConfirmDialog({ open, title, body, confirmLabel, cancelLabel = 'Cancel', destructive, onConfirm, onCancel, children }: ConfirmDialogProps) {
  const t = useTheme()
  return (
    <Overlay open={open} onClose={onCancel}>
      {open ? (
        // No exit animation: the Modal hides the moment `open` goes false, so one could never play, and on Android a
        // view left exiting inside a closing Modal can stay on screen.
        <View style={{ flex: 1, justifyContent: 'center', padding: t.space.xxl }}>
          {/* A tap outside cancels. Hidden from accessibility: the dialog has its own Cancel, and a second, screen-sized
              "Cancel" made screen readers (and the e2e tests) find the scrim, whose middle is the dialog, not a button. */}
          <Animated.View entering={FadeIn.duration(t.motion.fast)} style={[StyleSheet.absoluteFill, { backgroundColor: t.color.scrim }]}>
            <Pressable accessible={false} importantForAccessibility="no" style={{ flex: 1 }} onPress={onCancel} />
          </Animated.View>
          <Animated.View entering={arrive(t.motion.fast, t.scale.dialogFrom)} accessibilityViewIsModal
                         style={{ backgroundColor: t.color.surface, borderRadius: t.radius.card, padding: t.layout.cardPadding, gap: t.space.xl,
                                  shadowColor: t.color.shadow, ...t.shadow.floating }}>
            <View style={{ gap: t.space.sm }}>
              <Text variant="headingSmall">{title}</Text>
              <Text variant="body" tone="secondary">{body}</Text>
            </View>
            {children}
            <View style={{ flexDirection: 'row', justifyContent: 'flex-end', gap: t.space.sm }}>
              <Button label={cancelLabel} variant="ghost" onPress={onCancel} />
              <Button label={confirmLabel} variant={destructive ? 'danger' : 'primary'} onPress={onConfirm} />
            </View>
          </Animated.View>
        </View>
      ) : null}
    </Overlay>
  )
}
