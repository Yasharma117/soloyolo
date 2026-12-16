import { ScrollView, View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

export type ChipOption<T extends string> = { value: T; label: string; count?: number; disabled?: boolean }

/**
 * Pick one of a few. The chosen chip is filled, the rest outlined. `scroll` keeps it to
 * one line that slides sideways, for filters above a list; without it the chips wrap.
 */
export function ChipGroup<T extends string>({ options, value, onChange, scroll, label }: {
  options: ChipOption<T>[]; value: T; onChange: (v: T) => void; scroll?: boolean; label: string
}) {
  const t = useTheme()
  const chips = options.map((o) => {
    const on = o.value === value
    return (
      <Press key={o.value} accessibilityRole="radio" accessibilityState={{ selected: on, disabled: o.disabled }} disabled={o.disabled}
             onPress={() => onChange(o.value)} hitSlop={{ top: t.space.sm, bottom: t.space.sm, left: t.space.xs, right: t.space.xs }}
             style={{
               flexDirection: 'row', alignItems: 'center', gap: t.space.xs, height: t.size.control.sm, paddingHorizontal: t.space.md, borderRadius: t.radius.pill,
               backgroundColor: on ? t.color.inverse : t.color.surface, borderWidth: on ? 0 : t.stroke.hairline, borderColor: t.color.border,
               opacity: o.disabled ? t.opacity.disabled : 1,
             }}>
        <Text variant="smallStrong" tone={on ? 'inverse' : 'primary'}>{o.label}</Text>
        {o.count != null ? <Text variant="caption" tone={on ? 'inverse' : 'tertiary'}>{o.count}</Text> : null}
      </Press>
    )
  })
  return scroll ? (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} accessibilityRole="radiogroup" accessibilityLabel={label}
                contentContainerStyle={{ gap: t.space.sm, paddingHorizontal: t.layout.rowPaddingX }}>{chips}</ScrollView>
  ) : (
    <View accessibilityRole="radiogroup" accessibilityLabel={label} style={{ flexDirection: 'row', flexWrap: 'wrap', gap: t.space.sm }}>{chips}</View>
  )
}
