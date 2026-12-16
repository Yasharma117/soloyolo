import { View, type PressableProps, type ViewProps } from 'react-native'
import { Press, type PressProps } from '../../motion'
import { useTheme } from '../../theme'

export type SurfaceProps = ViewProps & {
  /** card: white on paper with a soft shadow. outline: hairline border, no shadow. raised: a tinted fill.
   *  dashed: an outline for a place something will go. */
  variant?: 'card' | 'outline' | 'raised' | 'dashed'
  radius?: 'lg' | 'xl' | 'card'
  padded?: boolean
  /** Makes the whole surface a Press: it gives under the finger like every card. */
  onPress?: PressableProps['onPress']
}

/** Anything that sits on the page as an object: cards, piles, grouped lists. */
export function Surface({ variant = 'card', radius = 'card', padded = true, onPress, style, ...rest }: SurfaceProps) {
  const t = useTheme()
  const look = [
    { borderRadius: t.radius[radius], padding: padded ? t.layout.cardPadding : 0 },
    variant === 'card' && { backgroundColor: t.color.surface, shadowColor: t.color.shadow, ...t.shadow.card },
    variant === 'outline' && { backgroundColor: t.color.surface, borderWidth: t.stroke.hairline, borderColor: t.color.border },
    variant === 'raised' && { backgroundColor: t.color.surfaceRaised },
    variant === 'dashed' && { borderWidth: t.stroke.thin, borderStyle: 'dashed' as const, borderColor: t.color.border },
    style,
  ]
  if (onPress) return <Press onPress={onPress} style={look} {...(rest as Omit<PressProps, 'style'>)} />
  return <View style={look} {...rest} />
}
