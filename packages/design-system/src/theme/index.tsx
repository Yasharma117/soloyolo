import { createContext, useContext, type ReactNode } from 'react'
import { useColorScheme } from 'react-native'
import { colors, curve, font, gesture, iconSize, layout, motion, opacity, radius, scale, shadow, size, space, spring, stroke, type, type ColorTokens } from '../tokens'

export type Scheme = 'light' | 'dark'

export type Theme = {
  scheme: Scheme
  color: ColorTokens
  space: typeof space
  layout: typeof layout
  radius: typeof radius
  stroke: typeof stroke
  size: typeof size
  opacity: typeof opacity
  type: typeof type
  shadow: typeof shadow
  motion: typeof motion
  curve: typeof curve
  spring: typeof spring
  scale: typeof scale
  gesture: typeof gesture
  iconSize: typeof iconSize
  serif: string
  serifMedium: string
}

function build(scheme: Scheme): Theme {
  return { scheme, color: colors[scheme], space, layout, radius, stroke, size, opacity, type, shadow, motion, curve, spring, scale, gesture, iconSize,
           serif: font.serif, serifMedium: font.serifMedium }
}

const themes = { light: build('light'), dark: build('dark') }
const Ctx = createContext<Scheme | null>(null)

/** Follows the device's light or dark setting unless `scheme` pins one (the catalog uses that). */
export function ThemeProvider({ scheme, children }: { scheme?: Scheme; children: ReactNode }) {
  const device = useColorScheme() === 'dark' ? 'dark' : 'light'
  return <Ctx.Provider value={scheme ?? device}>{children}</Ctx.Provider>
}

export function useTheme(): Theme {
  const pinned = useContext(Ctx)
  const device = useColorScheme() === 'dark' ? 'dark' : 'light'
  return themes[pinned ?? device]
}
