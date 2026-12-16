import { useEffect, useRef, type ComponentRef } from 'react'
import { StyleSheet, View } from 'react-native'
import { GestureDetector, useLongPressGesture } from 'react-native-gesture-handler'
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withTiming } from 'react-native-reanimated'
import Svg, { Line } from 'react-native-svg'
import type { MenuAnchor } from '../components/ActionMenu/ActionMenu'
import { Chip } from '../components/Chip/Chip'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { ease } from '../motion'
import { size } from '../tokens'
import { useTheme } from '../theme'
import { ago } from './types'

/** The round marker on the rail (and the rail's column). */
const MARKER = size.marker
/** How every reader stores a voice note (connectord, the export readers): the marker, then any caption. */
const VOICE = /^\[voice note\]\s*/i

/**
 * One message in a person's timeline, laid out as an activity feed: a marker on a dotted rail, who and when,
 * then the message in a bubble cut square where it leaves the rail. `isSource` marks the message a promise came from.
 * `isDone` marks the message that showed it was done.
 * Pass `last` on the final event so the rail stops there.
 * `highlighted` is the message you jumped to (a card's quote, "Show me"): the row lights up in the accent's soft tint,
 * holds it for `motion.pulse` so the eye finds it, then fades over `motion.slow`. It starts lit and only fades out, so
 * an Android with animations off leaves it lit rather than hidden; with reduced motion it stays lit.
 * `onLongPress`: a hold opens the message's actions (ActionMenu), passing where the row is so the menu can lift it in
 * place. Recognised natively, like PromiseCard's hold, so a busy JS thread can't turn it into a tap. Screen readers get
 * it as the "Show actions" action.
 */
export function TimelineEvent({ who, text, ts, fromMe, call, isSource, isDone, last, highlighted, onLongPress }: {
  who: string; text: string; ts: number; fromMe: boolean; call?: boolean; isSource?: boolean; isDone?: boolean; last?: boolean; highlighted?: boolean
  onLongPress?: (at?: MenuAnchor) => void
}) {
  const t = useTheme()
  const box = useRef<ComponentRef<typeof View>>(null)
  const held = () => {
    if (!onLongPress) return
    if (!box.current) return onLongPress()
    box.current.measureInWindow((x, y, width, height) => onLongPress(width && height ? { x, y, width, height } : undefined))
  }
  const hold = useLongPressGesture({ minDuration: t.gesture.holdMs, enabled: !!onLongPress, runOnJS: true, onActivate: held })
  const reduced = useReducedMotion()
  const name = fromMe ? 'You' : who
  const glow = useSharedValue(highlighted ? 1 : 0)
  useEffect(() => {
    glow.value = highlighted ? 1 : 0
    if (highlighted && !reduced) glow.value = withDelay(t.motion.pulse, withTiming(0, { duration: t.motion.slow, easing: ease.exit }))
  }, [highlighted, reduced, glow, t.motion.pulse, t.motion.slow])
  const lit = useAnimatedStyle(() => ({ opacity: glow.value }))
  return (
    <GestureDetector gesture={hold}>
    <View ref={box} collapsable={false} style={{ flexDirection: 'row', gap: t.space.md, paddingHorizontal: t.layout.rowPaddingX }}
          {...(onLongPress ? { accessibilityActions: [{ name: 'longpress', label: 'Show actions' }], onAccessibilityAction: held } : null)}>
      {highlighted ? <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: t.color.accentSoft }, lit]} /> : null}
      <View style={{ width: MARKER, alignItems: 'center' }}>
        <View style={{ width: MARKER, height: MARKER, borderRadius: t.radius.pill, alignItems: 'center', justifyContent: 'center',
                       backgroundColor: isSource ? t.color.accentSoft : t.color.surfaceRaised,
                       borderWidth: t.stroke.hairline, borderColor: isSource ? t.color.accent : t.color.border }}>
          <Icon name={call ? 'call' : fromMe ? 'arrow-up' : 'arrow-down'} size="xs" tone={isSource ? 'accent' : 'secondary'} />
        </View>
        {last ? null : (
          // drawn over the row, not inside its layout: an svg that sizes itself is 150 tall on web and stretches the row.
          // It starts a step under this marker and stops a step above the next one, centred on the marker.
          <View style={{ position: 'absolute', top: MARKER + t.space.xs, bottom: t.space.xs, left: (MARKER - t.stroke.thick) / 2, width: t.stroke.thick }}>
            <Svg width={t.stroke.thick} height="100%">
              <Line x1={1} y1={1} x2={1} y2="100%" stroke={t.color.border} strokeWidth={t.stroke.thick} strokeDasharray="0,6" strokeLinecap="round" />
            </Svg>
          </View>
        )}
      </View>
      <View style={{ flex: 1, gap: t.space.xs, paddingBottom: last ? t.space.md : t.space.xl }}>
        {/* as tall as the marker, so who and when sit on its centre line */}
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm, minHeight: MARKER }}>
          <Text variant="smallStrong">{name}</Text>
          <Text variant="caption" tone="tertiary">{ago(ts)}</Text>
          {isSource ? <Text variant="caption" tone="accent" style={{ marginLeft: 'auto' }}>The promise</Text>
            : isDone ? <Text variant="caption" tone="success" style={{ marginLeft: 'auto' }}>Where it was done</Text> : null}
        </View>
        {call ? (
          <Text variant="small" tone="tertiary">{fromMe ? 'You called' : `${who} called`}</Text>
        ) : (
          <View style={{ alignSelf: 'flex-start', maxWidth: '100%', paddingHorizontal: t.space.md, paddingVertical: t.space.sm,
                         borderRadius: t.radius.lg, borderTopLeftRadius: t.radius.xs,
                         backgroundColor: isSource ? t.color.accentSoft : t.color.surface,
                         borderWidth: isSource ? t.stroke.thin : t.stroke.hairline, borderColor: isSource ? t.color.accent : t.color.border }}>
            {VOICE.test(text) ? (
              // soloyolo has no transcript, so say a promise could be in there rather than show an empty bubble
              <View style={{ gap: t.space.xs }}>
                <Chip label="Voice note" />
                {text.replace(VOICE, '') ? <Text variant="body">{text.replace(VOICE, '')}</Text>
                  : <Text variant="small" tone="secondary">soloyolo can’t hear voice notes. Play it in the chat in case it holds a promise.</Text>}
              </View>
            ) : <Text variant="body">{text}</Text>}
          </View>
        )}
      </View>
    </View>
    </GestureDetector>
  )
}
