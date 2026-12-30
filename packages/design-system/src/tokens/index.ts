// The one source of truth for how soloyolo looks. Components read semantic tokens through
// useTheme(); nothing outside this folder writes a hex value (scripts/check.mjs enforces it).
//
// Two layers, as in most design systems:
//   palette  raw scales, named by hue and step. Never used directly by components.
//   semantic what a color is FOR (background, text, the urgent accent), per theme.

import { StyleSheet } from 'react-native'

export const palette = {
  paper: { 0: '#ffffff', 50: '#f6f4ef', 100: '#ece9e2', 200: '#e6e2d9', 300: '#d9d4c8', 500: '#66625a', 700: '#4d4a42', 900: '#16150f' },
  night: { 0: '#0e0d0b', 50: '#1a1916', 100: '#26241f', 200: '#2c2a25', 300: '#24221d', 500: '#9a958a', 700: '#c2bdb2', 900: '#f2efe8' },
  marigold: { 50: '#fbf1dc', 100: '#fbeccb', 200: '#fddca0', 300: '#f2b33d', 500: '#e8a317', 700: '#935300', 900: '#3a2b10', 950: '#ffc35a' },
  leaf: { 500: '#2fa864', 600: '#35c272', 700: '#276d4f', 400: '#5cc08e' },
  violet: { 100: '#ebe2ff', 500: '#6a5acd', 400: '#8b7dff', 900: '#231c35' },
  amber: { 200: '#fdd086', 400: '#fbad41' }, // the warm gradient on the one action that matters (from the Atoms redesign)
  // the Atoms redesign's accents: sun, tangerine and orchid for counts; indigo to lilac for a headline worth stopping on
  atoms: { sun: '#fbc157', tangerine: '#ff7b02', orchid: '#d15ff8', lilac: '#e299ff', indigo: '#4200ff', violet: '#d879fc', creamA: '#fff8ef', creamB: '#f3eadd' },
  stone: { 500: '#8a857a', 600: '#6a665d' },
  ember: { 100: '#fbe3e1', 500: '#d64545', 400: '#ff6b6b', 700: '#a32a2a', 900: '#3d1715' },
  sky: { 100: '#e1effa', 400: '#7cb8f2', 500: '#2f7fd1', 700: '#1f5f9e', 900: '#122a3d' },
  leafSoft: { 100: '#e2f1e9', 900: '#11261c' },
  white: '#ffffff',
  black: '#000000',
  shadow: '#2b2310',
} as const

const light = {
  background: palette.paper[50], // warm paper, never pure white as a page
  wash: palette.marigold[50], // the warm tint at the top of a screen, fading into the paper
  glowWarm: palette.marigold[200], // Atoms' ambient light: amber from the top left of a screen
  glowCool: palette.violet[100], // and lilac from the right
  warmFrom: palette.amber[200], // warm button, top
  warmTo: palette.amber[400], // warm button, bottom
  onWarm: palette.paper[900], // text on the warm button: dark in both themes
  series1: palette.atoms.sun, // counts that belong together, in order (SplitBar, numbered parts)
  series2: palette.atoms.tangerine,
  series3: palette.atoms.orchid,
  underlineFrom: palette.atoms.sun, // the gradient line under the parts of a promise
  underlineTo: palette.atoms.lilac,
  markInk: palette.paper[900], // the Wink mark: its eyes, and its smile in the promise gradient, as on the app icon
  markFrom: palette.atoms.tangerine,
  markTo: palette.atoms.orchid,
  insightFrom: palette.atoms.indigo, // the insight headline
  insightTo: palette.atoms.violet,
  cardWarmFrom: palette.atoms.creamA, // the insight card
  cardWarmTo: palette.atoms.creamB,
  surface: palette.paper[0], // cards sit on the paper
  surfaceRaised: palette.paper[100], // chips, search fields, pressed rows
  surfaceFloating: 'rgba(255,255,255,0.92)', // the tab bar over content
  surfaceFloatingOpaque: palette.paper[0], // the same bars on Android, where expo-blur doesn't blur, so a tint lets text show through
  // Text tones hold these contrasts on every background they sit on; scripts/check.mjs measures them in both themes.
  textPrimary: palette.paper[900], // and anything a person wrote: a quoted message is never quieter than this
  textSecondary: palette.paper[700], // 7:1 on the page and on cards
  textTertiary: palette.paper[500], // the quietest text there is: 4.5:1 everywhere (WCAG AA)
  border: palette.paper[200],
  texture: palette.paper[300], // the dot grid
  accent: palette.marigold[500], // what's urgent; the owed words in a sentence
  accentText: palette.marigold[700],
  accentSoft: palette.marigold[100],
  success: palette.leaf[500], // Done
  successText: palette.leaf[700],
  later: palette.violet[500], // Still on / Later
  neutralAction: palette.stone[500], // Not needed
  danger: palette.ember[500],
  dangerText: palette.ember[700],
  dangerSoft: palette.ember[100],
  successSoft: palette.leafSoft[100],
  info: palette.sky[500],
  infoText: palette.sky[700],
  infoSoft: palette.sky[100],
  scrim: 'rgba(22,21,15,0.32)', // behind sheets and dialogs
  inverse: palette.paper[900], // the selected tab, primary buttons
  onInverse: palette.paper[50],
  onColor: palette.white, // text on a colored fill
  qrInk: palette.paper[900], // a QR code is dark on white in both themes, or cameras miss it
  qrPaper: palette.white,
  shadow: palette.shadow,
  deviceInk: palette.black, // the web preview's phone frame: its bezel, island and camera hole
}

export type ColorTokens = { [K in keyof typeof light]: string }

const dark: ColorTokens = {
  background: palette.night[0],
  wash: palette.night[100],
  glowWarm: palette.marigold[900],
  glowCool: palette.violet[900],
  warmFrom: palette.amber[200],
  warmTo: palette.amber[400],
  onWarm: palette.paper[900],
  series1: palette.atoms.sun,
  series2: palette.atoms.tangerine,
  series3: palette.atoms.orchid,
  underlineFrom: palette.atoms.sun,
  underlineTo: palette.atoms.lilac,
  markInk: palette.paper[50], // bone on night, as on the dark app icon
  markFrom: palette.atoms.sun,
  markTo: palette.atoms.lilac,
  insightFrom: palette.violet[400],
  insightTo: palette.atoms.lilac,
  cardWarmFrom: palette.night[100],
  cardWarmTo: palette.night[50],
  surface: palette.night[50],
  surfaceRaised: palette.night[100],
  surfaceFloating: 'rgba(32,30,26,0.94)',
  surfaceFloatingOpaque: palette.night[50],
  textPrimary: palette.night[900],
  textSecondary: palette.night[700],
  textTertiary: palette.night[500],
  border: palette.night[200],
  texture: palette.night[300],
  accent: palette.marigold[300],
  accentText: palette.marigold[950],
  accentSoft: palette.marigold[900],
  success: palette.leaf[600],
  successText: palette.leaf[400],
  later: palette.violet[400],
  neutralAction: palette.stone[600],
  danger: palette.ember[400],
  dangerText: palette.ember[400],
  dangerSoft: palette.ember[900],
  successSoft: palette.leafSoft[900],
  info: palette.sky[400],
  infoText: palette.sky[400],
  infoSoft: palette.sky[900],
  scrim: 'rgba(0,0,0,0.55)',
  inverse: palette.night[900],
  onInverse: palette.night[0],
  onColor: palette.white,
  qrInk: palette.paper[900],
  qrPaper: palette.white,
  shadow: '#000000',
  deviceInk: palette.black,
}

export const colors = { light, dark }

/** Avatar orbs: two hues per person, chosen from the name so a person keeps their colors. */
export const orbs: readonly [string, string][] = [
  ['#ffb36b', '#f0567a'], ['#7fd1c7', '#4f7cf0'], ['#ffd36b', '#ff8a3d'], ['#b9a3ff', '#ff86c8'],
  ['#8fe3a1', '#2fa8a0'], ['#ffc9a8', '#c879ff'], ['#9ad0ff', '#6a5acd'], ['#ffe08a', '#7fd17a'],
]

/** 4-point grid, with 2 only for optical nudges (a hairline gap, text against an icon). Use the names, never
 *  numbers, and never arithmetic on them (`space.md + 2` is how a layout drifts off the grid; scripts/check.mjs fails it).
 *  Gaps between siblings come from the parent's `gap`, never from margins on the children. */
export const space = { none: 0, xxs: 2, xs: 4, sm: 8, md: 12, lg: 16, xl: 20, xxl: 24, xxxl: 32, huge: 40 } as const

/** Spacing with a job. Screens and blocks read these, so one change moves every screen the same way. */
export const layout = {
  gutter: space.xl, // a screen's left and right edge: titles, section labels, cards and row content share it
  sectionGap: space.xxl, // between two sections of a screen
  cardPadding: space.xl, // inside a card (Surface card, CheckInCard, InsightCard)
  cardGap: space.md, // between cards in a list
  rowPaddingX: space.xl, // list rows run to the edge; their content sits on the gutter
  rowPaddingY: space.md, // a list row's top and bottom
  stackGap: space.md, // between the parts inside a card
  tight: space.xs, // a title and its subtitle
  tabBarClearance: 128, // room at the end of a tab's scroller, so the last row clears the floating tab bar
  toastOffset: 72, // a toast sits this far above the bottom inset, over the tab bar
} as const

/** Radius grows with the object. */
export const radius = { xs: 2, sm: 6, md: 10, lg: 14, xl: 18, card: 28, pill: 999 } as const

/** Line weights. A hairline separates; 1 draws an outline you should notice (dashed, focus); 2 is a rule with weight. */
export const stroke = { hairline: StyleSheet.hairlineWidth, thin: 1, thick: 2 } as const

/** Fixed sizes of parts, so a 36 here and a 36 there are the same 36. */
export const size = {
  touch: 44, // the smallest thing a finger has to hit (Apple HIG, Material 48dp with hitSlop)
  control: { sm: 32, md: 44 }, // button heights
  iconButton: 36,
  avatar: { xs: 22, sm: 26, md: 34, lg: 40, xl: 76 },
  topBar: 52, // the bar every screen's title and close button sit in
  tabBar: 64, // the floating dock
  tile: 64, // a source's icon tile (ImportProgress)
  stepMark: 32, // the numbered circle of an onboarding step
  marker: 24, // a timeline event's circle
  statusMark: 88, // the big circle on a result screen
  radio: 20,
  toggle: { width: 50, height: 30, knob: 26 },
  dot: { sm: 6, md: 8 }, // status and unread dots
  badge: 18,
  grabber: { width: 36, height: 4 },
  progress: 4, // progress bars and step bars
  lockup: 40, // the soloyolo lockup (mark and wordmark) at the top of the first screen
  launchMark: 240, // the mark on the launch screen: app.json's expo-splash-screen imageWidth must match
} as const

/** Opacity with a meaning. Content never fades for decoration. */
export const opacity = { disabled: 0.4, muted: 0.3, pressed: 0.85 } as const

export const font = {
  /** The platform's own faces: nothing to download, native on every device. */
  sans: undefined as string | undefined,
  /** Newsreader, an editorial serif (Atoms' headlines), bundled with the app: titles, the greeting, promise
   *  sentences. Loaded by useDesignFonts(); the names are the families expo-font registers. */
  serif: 'Newsreader_400Regular',
  serifMedium: 'Newsreader_500Medium',
} as const

export type TypeVariant = keyof typeof type

/** Type scale: size / line height / weight. Hierarchy comes from size and weight, one step at a time. Screens never set
 *  fontSize, lineHeight or fontWeight; a size that's missing is added here (scripts/check.mjs enforces it). */
export const type = {
  display: { fontSize: 50, lineHeight: 54, fontWeight: '500', letterSpacing: -1.2 }, // serif: the date on Today
  title: { fontSize: 34, lineHeight: 39, fontWeight: '500', letterSpacing: -0.6 }, // serif: a screen's title
  headline: { fontSize: 28, lineHeight: 33, fontWeight: '400', letterSpacing: -0.4 }, // serif: the greeting
  heading: { fontSize: 24, lineHeight: 30, fontWeight: '700', letterSpacing: -0.4 }, // a person's name, a big number
  headingSmall: { fontSize: 20, lineHeight: 26, fontWeight: '700', letterSpacing: -0.2 }, // sheet and dialog titles
  subheading: { fontSize: 17, lineHeight: 22, fontWeight: '600', letterSpacing: 0 }, // a card's or row's title
  bodyLarge: { fontSize: 17, lineHeight: 22, fontWeight: '400', letterSpacing: 0 }, // menu rows, big tap targets
  body: { fontSize: 15, lineHeight: 21, fontWeight: '400', letterSpacing: 0 },
  bodyStrong: { fontSize: 15, lineHeight: 21, fontWeight: '600', letterSpacing: 0 },
  small: { fontSize: 13, lineHeight: 18, fontWeight: '400', letterSpacing: 0 },
  smallStrong: { fontSize: 13, lineHeight: 18, fontWeight: '600', letterSpacing: 0 }, // names over a card, chip labels
  caption: { fontSize: 12, lineHeight: 16, fontWeight: '500', letterSpacing: 0 },
  captionStrong: { fontSize: 12, lineHeight: 16, fontWeight: '600', letterSpacing: 0 }, // chip labels, counts
  label: { fontSize: 11, lineHeight: 14, fontWeight: '600', letterSpacing: 1.2 }, // uppercase section labels
  sentence: { fontSize: 22, lineHeight: 29, fontWeight: '400', letterSpacing: -0.2 }, // serif: a promise on a card
  sentenceSmall: { fontSize: 17, lineHeight: 22, fontWeight: '400', letterSpacing: -0.1 }, // serif: a promise in a row
  code: { fontSize: 30, lineHeight: 36, fontWeight: '700', letterSpacing: 4 }, // a pairing code read across to another screen
} as const

/** The variants set in the serif. Everything else is the platform sans. */
export const serifVariants: readonly TypeVariant[] = ['display', 'title', 'headline', 'sentence', 'sentenceSmall']

/** Elevation. Only things that float get a shadow: cards on the paper, the tab bar, menus, toasts. */
export const shadow = {
  card: { shadowOpacity: 0.08, shadowRadius: 28, shadowOffset: { width: 0, height: 12 }, elevation: 3 }, // Atoms: deep and soft
  floating: { shadowOpacity: 0.12, shadowRadius: 20, shadowOffset: { width: 0, height: 8 }, elevation: 6 },
} as const

/** Durations in ms. Nothing that answers a touch runs past `slow` (400); the two named exceptions are the Done flight
 *  (`flight`, about 460 ms with its landing) and idle loops on screens that are waiting. */
export const motion = {
  press: 100, // a press going in
  fast: 160, // small things: a toast leaving, a chip, an icon swap
  base: 220, // cards leaving, tabs, a fade between two states
  move: 250, // rows closing the gap a removed row left (Telegram Android ChatListItemAnimator)
  flight: 310, // the avatar arcing into the Undo toast after Done
  slow: 400, // sheets
  stagger: 40, // between items arriving one after another
  loaderBeat: 450, // one hop of the waiting dots
  loaderHold: 150, // the dots rest this long between hops
  roll: 15, // between digits of a count rolling over, left to right
  shrink: 200, // a held card drawing in before its menu opens
  pulse: 1600, // one ring of the import stage that is working
  toast: 3000, // a toast with nothing to undo stays this long
  toastUndo: 5000, // a toast with Undo stays longer, so there is time to press it
  splashFade: 160, // the native launch screen fading into the app's first frame (Android; iOS cuts)
  launchBeat: 120, // at launch, once the native screen has gone, the mark rests this long before it winks
  blink: 100, // the wink closing: the check drops flat onto the lid line
  fold: 250, // and folding back up into the check
} as const

/** Cubic-bezier curves, [x1, y1, x2, y2]. Use with Easing.bezier(...curve.out). */
export const curve = {
  out: [0.23, 1, 0.32, 1], // entrances: fast start, long settle (Android EASE_OUT_QUINT)
  settle: [0.38, 0.7, 0.125, 1], // sheets and cards landing (iOS .spring as a curve)
  move: [0.199, 0.011, 0.279, 0.91], // a list closing a gap (both Telegram clients)
  focus: [0.4, 0, 0, 1], // in-place changes: a highlight, the loader dots
  exit: [0.4, 0, 0.7, 0.2], // leaving: slow start, gone fast
  fold: [0.45, 0, 0.2, 1], // the wink's check folding up: eases in and lands softly, so the turn reads
} as const

/** Springs for Reanimated's withSpring. Physics springs always state mass: 1, because Reanimated defaults to 4.
 *  The duration-based ones use Reanimated's perceptual duration, which runs about 1.5x longer in real time:
 *  Telegram's 0.42 s menu is 280 here. Never port Telegram's overdamped mass 3 / 1000 / 500 spring: it crawls. */
export const spring = {
  settle: { mass: 1, stiffness: 555, damping: 47.1 }, // no bounce, about 280 ms: sheets, toasts, cards stepping forward
  press: { mass: 1, stiffness: 440, damping: 42 }, // no bounce, about 320 ms: a press coming back out
  pop: { mass: 1, stiffness: 440, damping: 24 }, // about 11% overshoot: a threshold crossed, a count arriving. Never on layout
  menu: { dampingRatio: 0.78, duration: 280 }, // the hold menu opening
  dismiss: { dampingRatio: 0.92, duration: 233 }, // a sheet flicked away, seeded with the finger's speed
} as const

/** Scales a press, a pop or a flight lands on. */
export const scale = { pressed: 0.97, menuFrom: 0.95, dialogFrom: 0.95, toastFrom: 0.96, popFrom: 0.8, popPeak: 1.1, swipeIconFrom: 0.65, swipeIconPeak: 1.1,
  tooltipFrom: 0.6, // a source tooltip grows from the touch
  ringTo: 2.4, // the import ring's pulse at its widest
  squashX: 1.07, squashY: 0.91, // the flying avatar landing on the toast
} as const

/** Gesture thresholds in points (and points per second), shared so every swipe commits at the same place. */
export const gesture = {
  swipeCommit: 75, // a row swipe commits here, with one tick
  deckCommit: 70, // the check-in deck skips a card here
  deckVelocity: 500,
  sheetVelocity: 300, // a flick faster than this closes a sheet
  sheetFraction: 0.1, // or a drag past this much of its height
  holdMs: 350, // a press becomes a hold
  holdShrink: 15, // a held card narrows by this many points before its menu opens
  slideArm: 12, // a finger slid this far onto a menu row arms it
  slideDisarm: 5, // and this far back off disarms it, so a row does not flicker on its edge
  deckTilt: 0.12, // radians of tilt per card width dragged
  shake: 4, // points a failed thing shakes side to side
  arc: 0.32, arcMin: 38, arcMax: 100, // the flight's arc: 0.32 of the distance, clamped to 38..100 points
  roll: 0.4, // a changed digit moves this much of its line height
  hop: 0.9, // a loader dot rises this much of its pitch (its size plus the gap)
} as const

export const iconSize = { xs: 12, sm: 14, md: 16, lg: 20, xl: 24, xxl: 32 } as const
