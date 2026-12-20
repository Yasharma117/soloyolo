import { View } from 'react-native'
import { Icon, type IconName } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

// on hold waits on someone else, not on you, so it isn't marigold: the accent is for what needs you now
const TONE = { on: 'success', hold: 'secondary', off: 'tertiary' } as const

/** A place soloyolo reads from, and whether it's working. Rows sit in a grouped Surface beside NavRows, with the same
 *  type, padding and full-width divider; pass `last` on the final one. */
export function SourceRow({ icon, name, state, tone, note, last }: { icon: IconName; name: string; state: string; tone: 'on' | 'off' | 'hold'; note: string; last?: boolean }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', alignItems: 'flex-start', gap: t.space.md, paddingHorizontal: t.layout.groupPadding, paddingVertical: t.layout.rowPaddingY,
                   borderBottomWidth: last ? 0 : t.stroke.hairline, borderBottomColor: t.color.border }}>
      {/* the icon sits on the name's line, whatever the note under it wraps to */}
      <View style={{ height: t.type.body.lineHeight, justifyContent: 'center' }}>
        <Icon name={icon} size="lg" tone="secondary" />
      </View>
      <View style={{ flex: 1, gap: t.layout.tight }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', gap: t.space.sm }}>
          <Text variant="body" numberOfLines={1} style={{ flexShrink: 1 }}>{name}</Text>
          <Text variant="small" tone={TONE[tone]}>{state}</Text>
        </View>
        <Text variant="small" tone="tertiary">{note}</Text>
      </View>
    </View>
  )
}
