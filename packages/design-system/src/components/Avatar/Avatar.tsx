import { LinearGradient } from 'expo-linear-gradient'
import { View } from 'react-native'
import { orbs, size, type TypeVariant } from '../../tokens'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

/** Kept as a name for the catalog and the skeletons; the values are the size.avatar token. */
export const AVATAR_SIZE = size.avatar
/** The initials' type step for each orb size: the nearest step to about 40% of its diameter, never below caption. */
const INITIALS: Record<keyof typeof AVATAR_SIZE, TypeVariant> = { xs: 'caption', sm: 'caption', md: 'smallStrong', lg: 'bodyStrong', xl: 'heading' }

export function initials(name: string): string {
  const words = name.replace(/[\uD800-\uDFFF()[\]{}.,!?'"@#*_~-]/g, '').trim().split(/\s+/)
  return ((words[0]?.[0] ?? '') + (words.length > 1 ? words[words.length - 1]![0] : '')).toUpperCase() || '?'
}

export function orbFor(name: string): readonly [string, string] {
  let h = 0
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return orbs[h % orbs.length]!
}

/** A person: a gradient orb with their initials. The same name always gets the same colors. */
export function Avatar({ name, size = 'md' }: { name: string; size?: keyof typeof AVATAR_SIZE }) {
  const px = AVATAR_SIZE[size]
  const [a, b] = orbFor(name)
  return (
    <LinearGradient colors={[a, b]} start={{ x: 0.15, y: 0.1 }} end={{ x: 0.9, y: 0.95 }}
                    style={{ width: px, height: px, borderRadius: px / 2, alignItems: 'center', justifyContent: 'center' }}>
      <Text variant={INITIALS[size]} tone="onColor">{initials(name)}</Text>
    </LinearGradient>
  )
}

/** Overlapping avatars for a group. */
export function Facepile({ names, size = 'md', max = 4 }: { names: string[]; size?: keyof typeof AVATAR_SIZE; max?: number }) {
  const t = useTheme()
  return (
    <View style={{ flexDirection: 'row' }}>
      {names.slice(0, max).map((n, i) => (
        <View key={`${n}${i}`} style={{ marginLeft: i ? -t.space.sm : 0, borderRadius: t.radius.pill, borderWidth: t.stroke.thick, borderColor: t.color.surface }}>
          <Avatar name={n} size={size} />
        </View>
      ))}
    </View>
  )
}
