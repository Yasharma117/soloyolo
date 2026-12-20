import { View } from 'react-native'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

export type ReadTick = { key: string; name: string; /** New items found in it. */ found: number; failed: boolean }

/**
 * A read pass showing its work: each chat ticks off as it's read, with what it found ("Priya · 2 new") or that it
 * failed ("Work group · failed"). Newest last, so the list grows downward under the progress line. No entering fade:
 * on an Android with animations off one can stop at its first frame and leave a row invisible.
 */
export function ReadTicks({ ticks }: { ticks: ReadTick[] }) {
  const t = useTheme()
  if (!ticks.length) return null
  return (
    <View style={{ gap: t.space.xs }}>
      {ticks.map((c) => (
        <View key={c.key} style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm }}>
          <Icon name={c.failed ? 'alert-circle' : 'checkmark-circle'} size="sm" tone={c.failed ? 'danger' : c.found ? 'success' : 'tertiary'} />
          <Text variant="small" tone={c.failed ? 'danger' : c.found ? 'primary' : 'secondary'} style={{ flex: 1 }} numberOfLines={1}>
            {`${c.name} · ${c.failed ? 'failed' : c.found ? `${c.found} new` : 'nothing new'}`}
          </Text>
        </View>
      ))}
    </View>
  )
}
