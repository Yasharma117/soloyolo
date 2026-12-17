import { LinearGradient } from 'expo-linear-gradient'
import { StyleSheet, View } from 'react-native'
import { GradientText } from '../components/GradientText/GradientText'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

/**
 * Something soloyolo noticed, said once (from the Atoms redesign's suggestion card, "Never Miss Twice"): an eyebrow
 * naming the span it covers, a small caps label, a serif headline in the insight gradient, and one sentence of why.
 * One on a screen; it should read like a friend's observation, not a report.
 */
export function InsightCard({ eyebrow, label, headline, body }: { /** The span the numbers cover: "The last 30 days" */ eyebrow: string; label: string; headline: string; body: string }) {
  const t = useTheme()
  return (
    <View style={{ marginHorizontal: t.layout.gutter, borderRadius: t.radius.card, overflow: 'hidden', borderWidth: t.stroke.thin, borderColor: t.color.surface,
                   shadowColor: t.color.shadow, ...t.shadow.card }}>
      <LinearGradient colors={[t.color.cardWarmFrom, t.color.cardWarmTo]} start={{ x: 0.9, y: 0.1 }} end={{ x: 0.1, y: 0.9 }} style={StyleSheet.absoluteFill} />
      <View style={{ paddingHorizontal: t.layout.cardPadding, paddingBottom: t.layout.cardPadding, gap: t.space.lg }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: t.space.xs, paddingVertical: t.space.md,
                       borderBottomWidth: t.stroke.hairline, borderBottomColor: t.color.border }}>
          <Icon name="sparkles" size="xs" tone="primary" />
          <Text variant="smallStrong">{eyebrow}</Text>
        </View>
        <View style={{ alignItems: 'center', gap: t.layout.stackGap }}>
          <Text variant="label" tone="tertiary" align="center">{label}</Text>
          <GradientText variant="title" align="center" colors={[t.color.insightFrom, t.color.insightTo]}>
            {headline}
          </GradientText>
          <Text variant="small" tone="secondary" align="center">{body}</Text>
        </View>
      </View>
    </View>
  )
}
