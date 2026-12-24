import { View } from 'react-native'
import { useTheme } from '../../theme'
import { Button } from '../Button/Button'
import { Icon } from '../Icon/Icon'
import { Text } from '../Text/Text'

/**
 * A section that failed to load: name what failed, say why in plain words, give the next
 * step. The rest of the screen keeps working; a whole failed screen is a StatusScreen.
 */
export function InlineError({ title, body, onRetry, retryLabel = 'Try again' }: { title: string; body: string; onRetry?: () => void; retryLabel?: string }) {
  const t = useTheme()
  return (
    <View accessibilityRole="alert" style={{ marginHorizontal: t.layout.gutter, alignItems: 'center', gap: t.space.md, padding: t.layout.cardPadding,
                                             backgroundColor: t.color.surface, borderRadius: t.radius.xl, borderWidth: t.stroke.hairline, borderColor: t.color.border }}>
      <Icon name="alert-circle" size="lg" tone="danger" />
      <View style={{ gap: t.layout.tight }}>
        <Text variant="bodyStrong" align="center">{title}</Text>
        <Text variant="small" tone="secondary" align="center">{body}</Text>
      </View>
      {onRetry ? <Button label={retryLabel} icon="refresh" size="sm" onPress={onRetry} /> : null}
    </View>
  )
}
