import { View } from 'react-native'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** What an empty list says: what's not here, and what happens next. */
export function EmptyState({ title, body }: { title: string; body?: string }) {
  const t = useTheme()
  return (
    <View style={{ marginHorizontal: t.layout.gutter, borderRadius: t.radius.card, borderWidth: t.stroke.thin, borderStyle: 'dashed', borderColor: t.color.border,
                   padding: t.layout.cardPadding, gap: t.layout.tight }}>
      <Text variant="sentence">{title}</Text>
      {body ? <Text variant="body" tone="secondary">{body}</Text> : null}
    </View>
  )
}
