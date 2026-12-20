import type { ReactNode } from 'react'
import { View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

export type ListRowProps = {
  lead?: ReactNode
  title?: ReactNode
  subtitle?: ReactNode
  trailing?: ReactNode
  children?: ReactNode
  onPress?: () => void
  highlighted?: boolean
  /** The hairline under the row. Turn it off on the last row of a group that has its own edge. */
  divider?: boolean
}

/** Every list is made of these: lead (an avatar or dot), the words, a trailing time or chevron. */
export function ListRow({ lead, title, subtitle, trailing, children, onPress, highlighted, divider = true }: ListRowProps) {
  const t = useTheme()
  return (
    <Press onPress={onPress} disabled={!onPress} pressScale={1}
           pressedStyle={highlighted ? undefined : { backgroundColor: t.color.surfaceRaised }}
           style={{
             flexDirection: 'row', alignItems: 'flex-start', gap: t.space.md, paddingHorizontal: t.layout.rowPaddingX, paddingVertical: t.layout.rowPaddingY,
             backgroundColor: highlighted ? t.color.accentSoft : t.color.background,
             borderBottomWidth: divider ? t.stroke.hairline : 0, borderBottomColor: t.color.border,
           }}>
      {lead}
      <View style={{ flex: 1, gap: t.layout.tight }}>
        {typeof title === 'string' ? <Text variant="bodyStrong" numberOfLines={1}>{title}</Text> : title}
        {typeof subtitle === 'string' ? <Text variant="small" tone="tertiary">{subtitle}</Text> : subtitle}
        {children}
      </View>
      {trailing}
    </Press>
  )
}
