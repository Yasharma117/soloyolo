import { LinearGradient } from 'expo-linear-gradient'
import { ActivityIndicator, StyleSheet } from 'react-native'
import { Press } from '../../motion'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Text } from '../Text/Text'

export type ButtonProps = {
  label: string
  onPress?: () => void
  /** One primary per screen. Secondary for the rest; ghost for low-stakes actions. `warm` is the Atoms-style gradient pill
   *  for the single action a card exists for (Still on, Adjust habit); never more than one on screen. */
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'warm' | 'soft'
  size?: 'sm' | 'md'
  icon?: IconName
  disabled?: boolean
  loading?: boolean
}

export function Button({ label, onPress, variant = 'secondary', size = 'md', icon, disabled, loading }: ButtonProps) {
  const t = useTheme()
  const fill = variant === 'primary' ? t.color.inverse : variant === 'secondary' ? t.color.surface : variant === 'soft' ? t.color.surfaceRaised : 'transparent'
  // the label, its icon and the spinner share one ink, so each reads on every fill
  const tone = variant === 'primary' ? 'inverse' : variant === 'danger' ? 'danger' : variant === 'warm' ? 'onWarm' : 'primary'
  const ink = variant === 'primary' ? t.color.onInverse : variant === 'warm' ? t.color.onWarm : variant === 'danger' ? t.color.dangerText : t.color.textPrimary
  return (
    <Press
      accessibilityRole="button" accessibilityLabel={label} disabled={disabled || loading} onPress={onPress}
      // a small button is 32 tall: the slop makes its target 48, the touch minimum
      hitSlop={size === 'sm' ? { top: t.space.sm, bottom: t.space.sm } : undefined}
      style={{
        height: size === 'sm' ? t.size.control.sm : t.size.control.md, paddingHorizontal: size === 'sm' ? t.space.md : t.space.lg,
        borderRadius: t.radius.pill, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: t.space.sm,
        backgroundColor: fill, opacity: disabled ? t.opacity.disabled : 1, overflow: 'hidden',
        borderWidth: variant === 'secondary' ? t.stroke.hairline : 0, borderColor: t.color.border,
      }}
    >
      {variant === 'warm' ? <LinearGradient colors={[t.color.warmFrom, t.color.warmTo]} start={{ x: 0.45, y: 0 }} end={{ x: 0.55, y: 1 }} style={StyleSheet.absoluteFill} /> : null}
      {loading ? <ActivityIndicator size="small" color={ink} /> : icon ? <Icon name={icon} size="md" tone={tone} /> : null}
      <Text variant={size === 'sm' ? 'smallStrong' : 'bodyStrong'} tone={tone === 'onWarm' ? 'primary' : tone}
            style={variant === 'warm' ? { color: ink } : undefined}>{label}</Text>
    </Press>
  )
}

export function IconButton({ icon, label, onPress }: { icon: IconName; label: string; onPress?: () => void }) {
  const t = useTheme()
  return (
    <Press accessibilityRole="button" accessibilityLabel={label} onPress={onPress} hitSlop={t.space.sm}
           style={{ width: t.size.iconButton, height: t.size.iconButton, borderRadius: t.radius.pill, alignItems: 'center', justifyContent: 'center',
                    backgroundColor: t.color.surface, borderWidth: t.stroke.hairline, borderColor: t.color.border }}>
      <Icon name={icon} size="lg" tone="primary" />
    </Press>
  )
}
