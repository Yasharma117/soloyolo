import { View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** Underline tabs for switching views inside a screen. The chosen tab's underline sits on the strip's hairline. */
export function Tabs<K extends string>({ items, value, onChange }: { items: { key: K; label: string }[]; value: K; onChange: (k: K) => void }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', gap: t.space.xxl, paddingHorizontal: t.layout.rowPaddingX, borderBottomWidth: t.stroke.hairline, borderBottomColor: t.color.border }}>
      {items.map((it) => {
        const on = it.key === value
        return (
          <Press key={it.key} accessibilityRole="tab" accessibilityState={{ selected: on }} onPress={() => onChange(it.key)} pressScale={1}
                 style={{ paddingVertical: t.space.md, borderBottomWidth: t.stroke.thick, borderBottomColor: on ? t.color.accent : 'transparent',
                          marginBottom: -t.stroke.hairline }}>
            <Text variant={on ? 'bodyStrong' : 'body'} tone={on ? 'primary' : 'tertiary'}>{it.label}</Text>
          </Press>
        )
      })}
    </View>
  )
}
