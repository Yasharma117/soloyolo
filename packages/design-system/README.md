# soloyolo design system

The full design reference and principles are in [docs/DESIGN-SYSTEM.md](../../docs/DESIGN-SYSTEM.md).

`@soloyolo/design-system`: the tokens, components and blocks every soloyolo screen is built from. React Native,
so one system serves iOS, Android and the web build. The app imports from here and nowhere else for its look;
lint fails the build when a screen goes around it.

Open the live catalog in the app: **Sources → Design system** (`/design`), in light or dark.

---

## What soloyolo is

A phone app that reads your chats (WhatsApp first; LinkedIn, Instagram and X from their exports) and each morning
shows the 1–3 things you said you'd do, or are waiting on, that matter today. Anything quiet for a few days is
assumed done. It is a nudge, not a backlog.

## Voice

Plain, warm, specific. The app talks like a friend who remembers, not a task manager.

- **Say the promise as a sentence.** "You said you'd send Rohan the rent agreement scan", "Waiting on Priya to
  share the hiring manager's email". Never "Task: rent agreement".
- **Second person** for you, first names for them. No "we".
- **Sentence case** everywhere; uppercase only in small spaced section labels.
- **Numbers as words** in the greeting ("three things"), as digits everywhere else.
- **Empty states say what's missing and what happens next.** "Nothing you said you'd do needs you today. Older
  things are assumed done, unless someone chases you about them."
- **Errors say what to do.** "Couldn't save that. Is soloyolo running on your Mac?"
- **No emoji** in the interface. They appear only inside quoted messages, as people wrote them.
- **Hinglish stays as written** in quotes. Don't translate people.

### Writing rules by component

| Where | Rule | Example |
|---|---|---|
| Screen title | Sentence case, at most 4 words, no end punctuation | Every screen |
| Subtitle | One sentence, what the screen is for | Everyone you talk to, closest first, with what you owe each other. |
| Button | Sentence case, verb first, at most 3 words | Open sources · Pair Telegram |
| Destructive button | Repeat the object, never Yes or Confirm | Unlink WhatsApp · Mute chat |
| Dialog title | Verb and object; a question only when it destroys something | Unlink WhatsApp? |
| Toast | Object and state, no exclamation | Chat muted · Marked done |
| Error | Name the object, the problem, the next step. Never "Something went wrong" | Couldn't read this file. Export it again as JSON, then try once more. |
| Banner | State, then its impact, one sentence each | WhatsApp isn't syncing. New promises won't show up until your Mac syncs again. |
| Empty state | What isn't here, then what happens next | Nothing you said you'd do needs you today. |
| Loading | What's happening, with three periods | Reading your chats... |
| Status chip | At most two words | Synced · On hold |
| Time | Relative under a day, the date after | 4 min ago · Apr 11, 2025 (`formatRelative`) |

Never in copy: em or en dashes, semicolons, exclamation marks, "oops", "just", "simply", "magic".

## Visual foundations

From the references the design was built on (Mobbin: Mesh, HEY, Atoms, Joi):

- **Paper, not white.** The page is warm paper (`background`); white is for cards on it (`surface`). Dark mode is
  warm near-black, not blue-black.
- **One accent: marigold.** It marks what's urgent (a due date, someone chasing) and underlines the owed words in a
  sentence. Never decoration. Green means Done, violet means Still on, stone means Not needed, each only on its
  swipe action.
- **Two faces.** The platform sans for the interface. A serif, Newsreader (bundled, loaded by
  `useDesignFonts()`), for what should read like writing, as in Atoms: screen titles (`display`, `title`), the
  greeting (`headline`) and promise sentences (`sentence`, `sentenceSmall`). Card headings, numbers and buttons
  stay sans (`heading`).
- **Hierarchy from size and weight**, one step at a time: title (a screen), headline (the greeting), heading (a name or
  a number), body, small, caption, label.
- **Space on a 4-point grid** (`space.*`). Gaps between siblings come from the parent's `gap`, never from margins.
- **One page column.** Titles, labels, cards and row content all sit 20 from the edge (`layout.gutter`). Sections
  are 24 apart (`layout.sectionGap`), cards 12 (`layout.cardGap`), with 20 inside a card and 16 inside a group.
- **Radius grows with the object:** 10 strips, 14 fields, toasts and tiles, 18 grouped lists and piles, 28 cards,
  sheets and dialogs, pill for buttons, chips and the tab bar.
- **Shadows are soft and warm** and only on things that float: cards (`shadow.card`), the tab bar, menus and toasts
  (`shadow.floating`), a toggle's knob (`shadow.control`). Lists sit flat on the paper with hairline dividers.
- **People are gradient orbs** with initials, two hues picked from the name, so a person always looks the same.
- **Texture once:** the dot grid behind Today's header, fading out. Nowhere else.
- **Ambient light** (Atoms): `Wash` puts an amber glow at the top left and a lilac one at the right
  (`glowWarm`, `glowCool`), gone a quarter of the way down.
- **Motion is quick and calm:** every value is a token (`motion`, `curve`, `spring`, `scale`, `gesture`). 100 ms
  presses, 160 ms small things, 220 ms leaving cards and toasts, 400 ms sheets, nothing that answers a touch past
  400 ms except the Done flight. Springs state `mass: 1`; no bounce on layout, a small pop only when a threshold
  is crossed. Everything tappable is a `Press` (from `motion/`): it gives to 0.97 and springs back; full-width rows
  tint instead (`pressScale={1}`). Swipes follow the finger 1:1 and tick once at the commit line (`haptic`).
  Nothing enters from opacity 0 (Android with animations off can freeze it there), and reduced motion turns
  movement off.

## Layers

```
src/
  tokens/      palette (raw) → semantic colors per theme, type scale, space, radius, shadow, motion, icon sizes
  theme/       ThemeProvider + useTheme(): follows the device, or pinned (the catalog pins it)
  components/  the parts: Text, Stack/Row, Surface, Divider, Icon, Button/IconButton, Chip (tones)/ReasonChips,
               Badge, Avatar/Facepile, SearchField, Tabs, SectionLabel, ListRow, EmptyState, Skeleton, DotGrid,
               Toast (provider + useToast), SwipeRow, Banner, BottomSheet, ConfirmDialog,
               SectionCard/KeyValueList/NavRow/NavList, StepHeader, Motion (FadeIn, Stagger, CountUp, Loader),
               StatusBadge (STATUS, statusOf), ChipGroup, OptionList, StatTile/StatRow, ReviewStrip, InlineError,
               ActionMenu, Toggle, TextField, SegmentedControl
  blocks/      whole patterns, imported as they are: Screen (Header, Body, Footer), StatusScreen, ReasonSheet, TodayHeader,
               PromiseCard, PromiseRow, PromiseSentence, PersonRow, QuietPile, PageTitle, PersonHeader,
               TimelineEvent, SourceRow, FloatingTabBar, OnboardingStep, ImportProgress, MergeSuggestion, EdgeRow, WeekReview
  format.ts    formatINR, formatCount, formatCompact, formatDate, formatRelative
  index.ts     the only import path: import { PromiseCard, useTheme } from '@soloyolo/design-system'
```

**Use a block if one fits, compose components if not, add a component if neither.** A screen that hand-builds a
card, a row or a tab bar is a bug.

New full screens start from `Screen` (header with back and title, scrolling body, footer with one primary action).
Result screens (imported, failed, waiting, not set up) are `StatusScreen`, never a hand-built centred icon.
**States have one vocabulary.** A promise's state is `statusOf(item)` and its words and colour come from `STATUS` via
`StatusBadge`. A screen never maps states to labels itself; a new state is added to `STATUS` and nowhere else.

**soloyolo suggests, you decide.** When a bank SMS or a group chat says something is settled, show it with
`ReviewStrip` and one action (Mark done). Never close it for the person.

**Pick the right chooser.** `ChipGroup` filters a list (a few short words). `SegmentedControl` switches two to four views of the same thing (Today / This week). `OptionList` is a choice that needs a
line of explanation, and marks soloyolo's own pick with why. `ReasonSheet` asks why after an action.

**A failed section is an `InlineError`**, naming what failed and the next step, with Try again. The rest of the
screen keeps working. A whole screen that can't load is a `StatusScreen`.

After an action that closes something without proof (Not needed), ask why with `ReasonSheet`: save first, ask
second, Skip always there. Never put a reason in front of the action.

**Screen chrome.** Every tab and the person page scroll in an `Animated.ScrollView` with `useScrollChrome()`, start with
`<Wash />`, and end with `<TopBar>`: clear at rest, filled with the title once content runs under it. Close and
back buttons live in the TopBar so they never scroll away. Pushed task and form screens (welcome, import, pair,
merges, week) use `Screen` instead. While data loads, show `CardSkeleton`/`RowSkeleton`
at the size of what's coming, never a blank screen.

Every screen and state is listed in the app at `/screens` (Sources → Every screen); add new routes there.

## Rules the build enforces

`npx expo lint` in `mobile/` (CI runs it) fails when a screen in `src/app/`:

- imports `Text`, `TextInput`, `Pressable`, `Touchable*`, `Button` or `Switch` from `react-native`
- imports icons, gradients or the swipeable directly
- imports from inside the package (`@soloyolo/design-system/src/...`)
- writes a hex or rgba color, or sets `fontFamily`

`npm run check -w @soloyolo/design-system` (`scripts/check.mjs`) fails, in the package and in `mobile/src`, on any raw
color, type value, spacing, radius, border width or duration, and on arithmetic on a token. `// ds-allow: <reason>`
excuses one line; colors have no escape hatch.

## Adding to it

1. Need a color, size or font? Add a **token** (semantic name for what it's for), in both themes.
2. Need a new part? Add a folder under `components/` with `Name.tsx` and `index.ts`, export it from `src/index.ts`,
   and add it to the catalog (`mobile/src/app/design.tsx`).
3. Need a new screen pattern twice? Make it a **block**.
4. Check light and dark in the catalog, then `npx tsc --noEmit` and `npx expo lint` in `mobile/`.

See `COMPONENT_PLAN.md` for what exists and what comes next.
