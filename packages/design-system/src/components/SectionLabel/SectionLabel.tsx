import type { ReactNode } from 'react'
import { View } from 'react-native'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** The small spaced uppercase label above a group of rows, on the rows' content edge. */
export function SectionLabel({ children, trailing }: { children: string; trailing?: ReactNode }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: t.layout.rowPaddingX,
                   marginTop: t.layout.sectionGap, marginBottom: t.space.sm }}>
      <Text variant="label" tone="tertiary">{children}</Text>
      {trailing}
    </View>
  )
}
