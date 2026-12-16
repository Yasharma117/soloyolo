import { View } from 'react-native'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** A dot (something new) or a small count. */
export function Badge({ count }: { count?: number }) {
  const t = useTheme()
  if (!count) return <View style={{ width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill, backgroundColor: t.color.accent }} />
  return (
    <View style={{ minWidth: t.size.badge, height: t.size.badge, paddingHorizontal: t.space.xs, borderRadius: t.radius.pill, backgroundColor: t.color.accent,
                   alignItems: 'center', justifyContent: 'center' }}>
      <Text variant="captionStrong" tone="onColor">{count}</Text>
    </View>
  )
}
