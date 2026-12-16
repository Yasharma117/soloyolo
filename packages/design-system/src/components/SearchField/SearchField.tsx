import { TextInput, View } from 'react-native'
import { useTheme } from '../../theme'
import { Icon } from '../Icon/Icon'

/** A search box on a raised fill, at a control's height. Typed text is bodyLarge, as in TextField. */
export function SearchField({ value, onChangeText, placeholder = 'Search' }: { value: string; onChangeText: (s: string) => void; placeholder?: string }) {
  const t = useTheme()
  // Size, weight and tracking from the type scale; no line height, which shifts a one-line input's text on iOS.
  const { fontSize, fontWeight, letterSpacing } = t.type.bodyLarge
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.sm, height: t.size.control.md, borderRadius: t.radius.lg,
                   paddingHorizontal: t.space.md, backgroundColor: t.color.surfaceRaised }}>
      <Icon name="search" size="md" tone="tertiary" />
      <TextInput value={value} onChangeText={onChangeText} placeholder={placeholder} placeholderTextColor={t.color.textTertiary}
                 accessibilityLabel={placeholder} style={{ flex: 1, color: t.color.textPrimary, fontSize, fontWeight, letterSpacing, paddingVertical: 0 }} />
    </View>
  )
}
