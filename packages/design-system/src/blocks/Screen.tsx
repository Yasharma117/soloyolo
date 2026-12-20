// The skeleton of a full screen: a header with an optional back button and a
// title block, a scrolling body, and a footer that sticks to the bottom with the screen's one primary action.
// It wears the same chrome as the tabs: the Wash at the top of the scroller, and a TopBar that holds the back button
// and fills in, with the title, once content scrolls under it.
import { Children, createContext, isValidElement, useContext, type ReactElement, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { IconButton } from '../components/Button/Button'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'
import { TopBar, Wash, useScrollChrome } from './ScrollChrome'

type HeaderProps = {
  title: string; subtitle?: string; onBack?: () => void; backIcon?: 'chevron-back' | 'chevron-down'; trailing?: ReactNode; children?: ReactNode
}

type Chrome = ReturnType<typeof useScrollChrome> & { header?: HeaderProps }
const ScreenChrome = createContext<Chrome | null>(null)

function Root({ children }: { children: ReactNode }) {
  const t = useTheme()
  const chrome = useScrollChrome()
  const head = Children.toArray(children).find((c): c is ReactElement<HeaderProps> => isValidElement(c) && c.type === Header)
  const header = head?.props
  // the title fades into the bar once the big title has scrolled under it (Lead puts it space.xs under a bar with buttons)
  const titleEnd = t.space.xs + t.type.title.lineHeight
  const at = header?.onBack || header?.trailing ? titleEnd : undefined
  return (
    <ScreenChrome.Provider value={{ ...chrome, header }}>
      <View style={{ flex: 1, backgroundColor: t.color.background }}>
        {children}
        {/* last, so it draws over the body; the back button sits on it and never scrolls away */}
        {header ? (
          <TopBar y={chrome.y} title={header.title} at={at}
                  leading={header.onBack ? <IconButton icon={header.backIcon ?? 'chevron-back'} label="Back" onPress={header.onBack} /> : undefined}
                  trailing={header.trailing} />
        ) : null}
      </View>
    </ScreenChrome.Provider>
  )
}

/** Title at most four words, no end punctuation, in the serif `title` like every tab's PageTitle. Subtitle one sentence
 *  that says what the screen is for. The back button and `trailing` go on the TopBar; the title, subtitle and
 *  `children` draw at the top of Screen.Body and scroll with it. */
function Header(_: HeaderProps) {
  return null
}

/** The title block at the top of the body: under the TopBar when it holds a button, at the status bar when it doesn't. */
function Lead({ header }: { header?: HeaderProps }) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  if (!header) return <View style={{ height: insets.top }} />
  const bar = !!(header.onBack || header.trailing)
  return (
    // the same title block as a tab's PageTitle: md under the status bar, and lg from the subtitle to the first thing
    <View style={{ paddingTop: bar ? insets.top + t.size.topBar : insets.top, paddingHorizontal: t.layout.gutter, paddingBottom: t.space.lg, gap: t.space.md }}>
      <View style={{ paddingTop: bar ? t.space.xs : t.space.md, gap: t.layout.tight }}>
        <Text variant="title">{header.title}</Text>
        {header.subtitle ? <Text variant="body" tone="secondary">{header.subtitle}</Text> : null}
      </View>
      {header.children}
    </View>
  )
}

function Body({ children, scroll = true }: { children: ReactNode; scroll?: boolean }) {
  const t = useTheme()
  const chrome = useContext(ScreenChrome)
  if (!scroll) {
    return (
      <View style={{ flex: 1 }}>
        <Wash />
        <Lead header={chrome?.header} />
        <View style={{ flex: 1, gap: t.layout.sectionGap }}>{children}</View>
      </View>
    )
  }
  return (
    <Animated.ScrollView showsVerticalScrollIndicator={false} style={{ flex: 1 }} onScroll={chrome?.onScroll} scrollEventThrottle={16}
                         contentContainerStyle={{ paddingBottom: t.space.xxl }}>
      <Wash />
      <Lead header={chrome?.header} />
      <View style={{ gap: t.layout.sectionGap }}>{children}</View>
    </Animated.ScrollView>
  )
}

/** Sticks to the bottom above the home indicator. Put one primary Button here; secondary actions above it. */
function Footer({ children }: { children: ReactNode }) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  return (
    <View style={{ paddingHorizontal: t.layout.gutter, paddingTop: t.space.md, paddingBottom: Math.max(insets.bottom, t.space.lg), gap: t.space.sm,
                   borderTopWidth: t.stroke.hairline, borderTopColor: t.color.border, backgroundColor: t.color.background }}>
      {children}
    </View>
  )
}

export const Screen = Object.assign(Root, { Header, Body, Footer })
