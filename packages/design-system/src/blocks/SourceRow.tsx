import { View } from 'react-native'
import { Icon, type IconName } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

const TONE = { on: 'success', hold: 'accent', off: 'tertiary' } as const

/** A place soloyolo reads from, and whether it's working. Rows sit in a grouped Surface; pass `last` on the final one. */
export function SourceRow({ icon, name, state, tone, note, last }: { icon: IconName; name: string; state: string; tone: 'on' | 'off' | 'hold'; note: string; last?: boolean }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', alignItems: 'flex-start', paddingLeft: t.space.lg, gap: t.space.md }}>
      {/* the icon sits on the name's line, whatever the note under it wraps to */}
      <View style={{ height: t.type.bodyLarge.lineHeight, marginTop: t.space.md, justifyContent: 'center' }}>
        <Icon name={icon} size="lg" tone="secondary" />
      </View>
      {/* the divider starts at the words, not under the icon */}
      <View style={{ flex: 1, gap: t.space.xxs, paddingVertical: t.space.md, paddingRight: t.space.lg,
                     borderBottomWidth: last ? 0 : t.stroke.hairline, borderBottomColor: t.color.border }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', gap: t.space.sm }}>
          <Text variant="bodyLarge">{name}</Text>
          <Text variant="small" tone={TONE[tone]}>{state}</Text>
        </View>
        <Text variant="small" tone="secondary">{note}</Text>
      </View>
    </View>
  )
}
