import type { ReactNode } from 'react'
import { View } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Text } from '../Text/Text'

/** A titled group on the paper: settings, a person's details, an import summary. The title sits on the rows' left edge. */
export function SectionCard({ title, action, children }: { title?: string; action?: { label: string; onPress: () => void }; children: ReactNode }) {
  const t = useTheme()
  return (
    <View style={{ marginHorizontal: t.layout.gutter, gap: t.space.sm }}>
      {title || action ? (
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: t.layout.groupPadding }}>
          {title ? <Text variant="label" tone="tertiary">{title}</Text> : <View />}
          {action ? <Press accessibilityRole="button" onPress={action.onPress} hitSlop={{ top: t.space.lg, bottom: t.space.lg, left: t.space.sm, right: t.space.sm }}>
              <Text variant="smallStrong">{action.label}</Text>
            </Press> : null}
        </View>
      ) : null}
      <View style={{ backgroundColor: t.color.surface, borderRadius: t.radius.xl, borderWidth: t.stroke.hairline, borderColor: t.color.border, overflow: 'hidden' }}>
        {children}
      </View>
    </View>
  )
}

/** Label and value pairs inside a SectionCard: "Messages 5,602", "Last sync 4 min ago". */
export function KeyValueList({ items }: { items: { label: string; value: string; tone?: 'primary' | 'accent' | 'success' | 'danger'; emphasis?: boolean }[] }) {
  const t = useTheme()
  return (
    <View>
      {items.map((it, i) => (
        <View key={it.label} style={{ flexDirection: 'row', justifyContent: 'space-between', gap: t.space.md, paddingHorizontal: t.layout.groupPadding, paddingVertical: t.layout.rowPaddingY,
                                      borderTopWidth: i ? t.stroke.hairline : 0, borderTopColor: t.color.border }}>
          <Text variant="body" tone="secondary">{it.label}</Text>
          <Text variant={it.emphasis ? 'bodyStrong' : 'body'} tone={it.tone ?? 'primary'} style={{ flexShrink: 1, textAlign: 'right' }}>{it.value}</Text>
        </View>
      ))}
    </View>
  )
}

export type NavRowProps = {
  icon?: IconName
  /** Any leading element instead of the icon: an Avatar, a NetworkIcon. */
  lead?: ReactNode
  label: string
  /** A second line under the label. */
  description?: string
  value?: string
  /** Any trailing element before the chevron: a StatusBadge, a count. */
  trailing?: ReactNode
  onPress?: () => void
  first?: boolean
}

/** A row that goes somewhere: icon or lead, label and description, a value, chevron when tappable. */
export function NavRow({ icon, lead, label, description, value, trailing, onPress, first }: NavRowProps) {
  const t = useTheme()
  return (
    <Press accessibilityRole={onPress ? 'button' : undefined} onPress={onPress} disabled={!onPress}
           pressScale={1} pressedStyle={{ backgroundColor: t.color.surfaceRaised }}
           style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.md, paddingHorizontal: t.layout.groupPadding, paddingVertical: t.layout.rowPaddingY,
                    borderTopWidth: first ? 0 : t.stroke.hairline, borderTopColor: t.color.border }}>
      {lead ?? (icon ? <Icon name={icon} size="lg" tone="secondary" /> : null)}
      <View style={{ flex: 1, gap: t.layout.tight }}>
        <Text variant="body" numberOfLines={1}>{label}</Text>
        {description ? <Text variant="small" tone="tertiary" numberOfLines={2}>{description}</Text> : null}
      </View>
      {value ? <Text variant="body" tone="tertiary">{value}</Text> : null}
      {trailing}
      {onPress ? <Icon name="chevron-forward" size="md" tone="tertiary" /> : null}
    </Press>
  )
}

export function NavList({ rows }: { rows: (Omit<NavRowProps, 'first'> & { key?: string })[] }) {
  return <View>{rows.map((r, i) => <NavRow {...r} key={r.key ?? r.label} first={i === 0} />)}</View>
}
