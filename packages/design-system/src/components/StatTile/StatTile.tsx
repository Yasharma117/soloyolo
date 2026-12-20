import type { ReactNode } from 'react'
import { View } from 'react-native'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** A number with its label above and a hint below. `plain` drops the card, for use inside one. */
export function StatTile({ label, value, hint, tone = 'primary', plain }: {
  label: string; value: string; hint?: string; tone?: 'primary' | 'accent' | 'success' | 'danger'; plain?: boolean
}) {
  const t = useTheme()
  return (
    <View style={[{ flex: 1, minWidth: 0, gap: t.layout.tight },
                  !plain && { backgroundColor: t.color.surface, borderRadius: t.radius.lg, borderWidth: t.stroke.hairline, borderColor: t.color.border,
                              padding: t.space.md }]}>
      <Text variant="caption" tone="tertiary" numberOfLines={1}>{label}</Text>
      <Text variant="headingSmall" tone={tone} numberOfLines={1}>{value}</Text>
      {hint ? <Text variant="caption" tone="tertiary" numberOfLines={1}>{hint}</Text> : null}
    </View>
  )
}

/** Tiles of equal width in one row. Three at most on a phone. */
export function StatRow({ children }: { children: ReactNode }) {
  const t = useTheme()
  return <View style={{ flexDirection: 'row', gap: t.space.sm, paddingHorizontal: t.layout.gutter }}>{children}</View>
}
