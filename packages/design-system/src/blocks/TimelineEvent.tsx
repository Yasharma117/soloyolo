import { View } from 'react-native'
import Svg, { Line } from 'react-native-svg'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { size } from '../tokens'
import { useTheme } from '../theme'
import { ago } from './types'

/** The round marker on the rail (and the rail's column). */
const MARKER = size.marker

/**
 * One message in a person's timeline, laid out as an activity feed: a marker on a dotted rail, who and when,
 * then the message in a bubble cut square where it leaves the rail. `isSource` marks the message a promise came from.
 * Pass `last` on the final event so the rail stops there.
 */
export function TimelineEvent({ who, text, ts, fromMe, call, isSource, last }: {
  who: string; text: string; ts: number; fromMe: boolean; call?: boolean; isSource?: boolean; last?: boolean
}) {
  const t = useTheme()
  const name = fromMe ? 'You' : who
  return (
    <View style={{ flexDirection: 'row', gap: t.space.md, paddingHorizontal: t.layout.rowPaddingX }}>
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
          {isSource ? <Text variant="caption" tone="accent" style={{ marginLeft: 'auto' }}>The promise</Text> : null}
        </View>
        {call ? (
          <Text variant="small" tone="tertiary">{fromMe ? 'You called' : `${who} called`}</Text>
        ) : (
          <View style={{ alignSelf: 'flex-start', maxWidth: '100%', paddingHorizontal: t.space.md, paddingVertical: t.space.sm,
                         borderRadius: t.radius.lg, borderTopLeftRadius: t.radius.xs,
                         backgroundColor: isSource ? t.color.accentSoft : t.color.surface,
                         borderWidth: isSource ? t.stroke.thin : t.stroke.hairline, borderColor: isSource ? t.color.accent : t.color.border }}>
            <Text variant="body">{text}</Text>
          </View>
        )}
      </View>
    </View>
  )
}
