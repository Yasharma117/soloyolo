import { View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Icon } from '../Icon/Icon'
import { Text } from '../Text/Text'

export type Option<T extends string> = {
  value: T
  label: string
  /** Under the label: what picking it means. */
  description?: string
  /** On the right: a date, a count. */
  trailing?: string
  disabled?: boolean
  /** soloyolo's pick, with why underneath. At most one per list. */
  suggested?: string
}

/**
 * One choice from a short list, one per line inside one card, a radio on the left.
 * Use it when the options need a word of explanation; when they don't, use ChipGroup.
 */
export function OptionList<T extends string>({ options, value, onChange, label }: {
  options: Option<T>[]; value: T; onChange: (v: T) => void; label: string
}) {
  const t = useTheme()
  const radio = t.size.radio
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel={label}
          style={{ backgroundColor: t.color.surface, borderRadius: t.radius.xl, borderWidth: t.stroke.hairline, borderColor: t.color.border, overflow: 'hidden' }}>
      {options.map((o, i) => {
        const on = o.value === value
        return (
          <Press key={o.value} accessibilityRole="radio" accessibilityState={{ checked: on, disabled: o.disabled }} disabled={o.disabled}
                 onPress={() => onChange(o.value)} pressScale={1} pressedStyle={{ backgroundColor: t.color.surfaceRaised }}
                 style={{ flexDirection: 'row', alignItems: 'flex-start', gap: t.space.md, paddingHorizontal: t.layout.groupPadding, paddingVertical: t.layout.rowPaddingY,
                          opacity: o.disabled ? t.opacity.disabled : 1, borderTopWidth: i ? t.stroke.hairline : 0, borderTopColor: t.color.border }}>
            {/* the radio sits on the label's first line, centred on it */}
            <View style={{ height: t.type.bodyStrong.lineHeight, justifyContent: 'center' }}>
              <View style={{ width: radio, height: radio, borderRadius: t.radius.pill, alignItems: 'center', justifyContent: 'center',
                             backgroundColor: on ? t.color.inverse : 'transparent', borderWidth: on ? 0 : t.stroke.thick, borderColor: t.color.border }}>
                {on ? <View style={{ width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill, backgroundColor: t.color.onInverse }} /> : null}
              </View>
            </View>
            <View style={{ flex: 1, gap: t.layout.tight }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.xs }}>
                <Text variant="bodyStrong" style={{ flexShrink: 1 }}>{o.label}</Text>
                {o.suggested ? <Icon name="sparkles" size="xs" tone="tertiary" /> : null}
              </View>
              {o.description ? <Text variant="small" tone="tertiary">{o.description}</Text> : null}
              {o.suggested ? <Text variant="small" tone="secondary">{o.suggested}</Text> : null}
            </View>
            {o.trailing ? (
              <View style={{ height: t.type.bodyStrong.lineHeight, justifyContent: 'center' }}>
                <Text variant="caption" tone="tertiary">{o.trailing}</Text>
              </View>
            ) : null}
          </Press>
        )
      })}
    </View>
  )
}
