import { View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/**
 * A quiet line under something soloyolo isn't sure of, with a coloured bar on the left and one action.
 * Here: a bank SMS or a group chat suggests a promise is settled, but only you close it.
 * `actions` puts two answers on their own line under the message instead ("Show me", "Still open").
 */
export function ReviewStrip({ message, actionLabel, onAction, actions, tone = 'info' }: {
  message: string; actionLabel?: string; onAction?: () => void; actions?: { label: string; onPress: () => void }[]
  tone?: 'info' | 'success' | 'danger' | 'accent'
}) {
  const t = useTheme()
  return (
    <View accessibilityRole="summary" style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.md, overflow: 'hidden', borderRadius: t.radius.md,
                                               backgroundColor: t.color.surfaceRaised, borderWidth: t.stroke.hairline, borderColor: t.color.border,
                                               paddingHorizontal: t.space.md, paddingVertical: t.space.sm }}>
      <View style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: t.stroke.thick, backgroundColor: t.color[tone] }} />
      <View style={{ flex: 1, gap: t.space.xs }}>
        <Text variant="small" tone="secondary" numberOfLines={2}>{message}</Text>
        {actions?.length ? (
          <View style={{ flexDirection: 'row', gap: t.space.lg }}>
            {actions.map((a) => (
              <Press key={a.label} accessibilityRole="button" onPress={a.onPress} hitSlop={t.space.md}>
                <Text variant="smallStrong" tone="accent">{a.label}</Text>
              </Press>
            ))}
          </View>
        ) : null}
      </View>
      {actionLabel && onAction && !actions?.length ? (
        <Press accessibilityRole="button" onPress={onAction} hitSlop={t.space.md}>
          <Text variant="smallStrong" tone="accent">{actionLabel}</Text>
        </Press>
      ) : null}
    </View>
  )
}
