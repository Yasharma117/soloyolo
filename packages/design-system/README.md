# soloyolo design system

The full design reference and principles are in [docs/DESIGN-SYSTEM.md](../../docs/DESIGN-SYSTEM.md).

`@soloyolo/design-system`: the tokens, components and blocks every soloyolo screen is built from. React Native,
so one system serves iOS, Android and the web build. The app imports from here and nowhere else for its look;
lint fails the build when a screen goes around it.

Open the live catalog in the app: **Sources → Design system** (`/design`), in light or dark.

---

## What soloyolo is

A phone app that reads your chats (WhatsApp first; LinkedIn, Instagram and X from their exports) and each morning
shows the one to three things you said you'd do, or are waiting on, that matter today. Anything quiet for a few days is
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
  sentence. Never decoration. The one exception is the toast's Undo: on the dark toast it is the only thing that
  reads as a button. Green means Done, violet means Still on, stone means Not needed, each only on its swipe action.
- **Two faces.** The platform sans for the interface. A serif, Newsreader (bundled, loaded by
  `useDesignFonts()`), for what should read like writing, as in Atoms: screen titles and a person's name (`title`),
  the greeting (`headline`), promise sentences (`sentence`, `sentenceSmall`) and the one huge figure a screen may
  have (`display`). Card headings, numbers and buttons stay sans (`subheading`, `heading`).
- **Hierarchy from size and weight**, one step at a time: title (a screen), headline (the greeting), heading (a
  result's title or a big number), body, small, caption, label.
- **Space on a 4-point grid** (`space.*`). Gaps between siblings come from the parent's `gap`, never from margins.
- **One page column.** Titles, labels, cards and row content all sit 20 from the edge (`layout.gutter`). Sections
  are 24 apart (`layout.sectionGap`), cards 12 (`layout.cardGap`), with 20 inside a card and 16 inside a group.
- **Radius grows with the object:** 2 rails and progress bars, 10 strips, 14 fields, toasts and stat tiles, 18
  grouped lists, piles and banners, 28 cards, sheets and dialogs, pill for buttons, chips and the tab bar.
- **Shadows are soft and warm** and only on things that float: cards (`shadow.card`), the tab bar, menus, dialogs,
  toasts and the source tooltip (`shadow.floating`), a toggle's knob and a segment's thumb (`shadow.control`). Lists
  sit flat on the paper with hairline dividers.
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
  movement off. The one dim layer that fades in, the shared `Scrim` under menus and dialogs, does it on a timing,
  never a layout animation, so it can't stall clear.

## Layers

```
src/
  tokens/      palette (raw) → semantic colors per theme; type, font, space, layout, radius, stroke, size,
               opacity, shadow, motion, curve, spring, scale, gesture, iconSize
  theme/       ThemeProvider + useTheme(): follows the device, or pinned (the catalog pins it); useDesignFonts()
  motion/      Press (everything tappable), ease (the curves for Reanimated), haptic (one buzz per gesture)
  components/  the parts, listed below
  blocks/      whole patterns, imported as they are, listed below
  format.ts    formatINR, formatCount, plural, formatCompact, formatDate, formatRelative, formatBack
  index.ts     the only import path: import { PromiseCard, useTheme } from '@soloyolo/design-system'
```

### Components

- `Text`: all text, by type variant and tone.
- `GradientText`: one phrase per screen filled with a gradient (the insight headline).
- `Stack`, `Row`: layout; space between children comes from `gap`.
- `Surface`: an object on the page, as a card, outline, raised fill or dashed placeholder.
- `Divider`: a hairline between two sections that are actually different.
- `DotGrid`: the dotted paper behind Today's header, and nowhere else.
- `Icon`, `NetworkIcon`: the allow listed Ionicons, and a messaging network's glyph.
- `Button`, `IconButton`: actions (primary, secondary, ghost, danger, warm, soft; sm or md).
- `Toggle`: on or off for a setting that applies at once, in a NavRow's `trailing`.
- `ActionMenu`: a hold's actions, with the held thing lifted above them.
- `Chip`, `ReasonChips`: a short status or reason; `hot` marks what's urgent.
- `ChipGroup`: pick one of a few short words, to filter a list.
- `SegmentedControl`: switch between two to four views of the same thing.
- `Tabs`: underline tabs between different content on one screen.
- `OptionList`: a choice that needs a line of explanation, with soloyolo's own pick marked.
- `Badge`: a dot for something new, or a small count.
- `Avatar`, `Facepile`: a person's gradient orb with initials, and a group of them.
- `StatusBadge` (`STATUS`, `statusOf`): the only place a promise's state gets its word and colour.
- `ListRow`: every list row, with lead, words and a trailing time or chevron.
- `SectionLabel`: the small uppercase label above a group, on the gutter.
- `SectionCard`, `KeyValueList`, `NavRow`, `NavList`: a titled group on the paper. The title has no padding of its
  own and sits on the page gutter with every SectionLabel; only the rows inside are inset (`layout.groupPadding`).
- `SwipeRow` (`useSwipeTap`): swipe a row or card for Done or Not needed, with one tick at the commit line.
- `StatTile`, `StatRow`: a number with its label and hint, and tiles side by side.
- `SplitBar`: a whole split into up to three parts.
- `SearchField`: a search box on a raised fill.
- `TextField`: a few words or a note, with its label, hint and error.
- `StepHeader`: "Step 2 of 3" and a segmented bar.
- `QRCode`: a code to scan, dark on white in both themes.
- `Toast` (`ToastProvider`, `useToast`): what happened a moment ago, with Undo in marigold, the one accent exception.
- `Banner`: a state worth knowing before reading the screen.
- `ReviewStrip`: soloyolo isn't sure, and one action lets you confirm.
- `InlineError`: one section failed; the rest of the screen keeps working.
- `EmptyState`: what isn't here, and what happens next.
- `Skeleton`, `CardSkeleton`, `RowSkeleton`: placeholders at the size of what's coming.
- `Motion` (`riseIn`, `FadeIn`, `Stagger`, `CountUp`, `Loader`): entrances that rise instead of fading, and waiting dots.
- `RollingNumber`: a count on a screen that rolls only the digits that change.
- `SourceTooltip`: the quote a promise came from, grown from the touch.
- `BottomSheet`: a secondary choice or picker.
- `ConfirmDialog`: a decision that destroys something or is hard to undo.

Two shared parts are internal and not exported. `Overlay` is the layer sheets, dialogs, the hold menu and the
source tooltip sit on. `Scrim` is the dim layer under ActionMenu and ConfirmDialog: it fades in over `motion.fast` on
a timing, never a layout animation, and a tap on it closes. BottomSheet draws its own scrim, which thins as the
sheet is dragged down.

### Blocks

- `Screen` (`Header`, `Body`, `Footer`): a pushed task or form screen with one primary action.
- `StatusScreen`: a result, such as imported, failed, waiting or not set up.
- `Wash`, `TopBar`, `useScrollChrome`: the scroll chrome of every tab and the person page.
- `PageTitle`: a tab's title and one line saying what it's for.
- `FloatingTabBar`: the floating dock with its sliding pill.
- `TodayHeader`: the date and the serif greeting at the top of Today.
- `PromiseCard` (`Quote`): Today's card, to swipe, tap or hold.
- `PromiseRow`: a promise in a list.
- `PromiseSentence` (`saySentence`, `sayAction`): a promise said as a sentence, its owed words underlined.
- `PromiseParts`: a promise taken apart into numbered parts.
- `CheckInCard`: one quiet promise, asked about plainly.
- `InsightCard`: something soloyolo noticed, said once.
- `QuietPile`: everything assumed done, in one pile.
- `PersonHeader`: the top of a person's page, with their name, orb and actions.
- `PersonRow`: a person in a list.
- `TimelineEvent`: one message in a person's timeline.
- `EdgeRow`: who knows whom, with the line that says so.
- `SourceRow`: a place soloyolo reads from, and whether it's working.
- `MergeSuggestion`: "Same person?" with the two chats side by side.
- `NudgeSheet` (`nudgeDrafts`): ready messages to nudge someone, opened in WhatsApp for you to send.
- `ReasonSheet`: asks why after an action, with Skip.
- `OnboardingStep`, `PairingCode`: one step of first run, and the code you read across to another screen.
- `ImportProgress`: an export being read, stage by stage.
- `ReadTicks`: a read pass ticking off each chat as it goes.
- `WeekReview`: Sunday's review, the week in a sentence and its split.
- `KeywordField` (`withDraft`): words kept as chips, for a muted chat's keywords.

`blocks/types.ts` holds `PromiseItem` and the short times `ago()` and `agoText()`.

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
merges, week, every screen) use `Screen` instead. While data loads, show `CardSkeleton`/`RowSkeleton`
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
4. Check light and dark in the catalog, then run `node packages/design-system/scripts/check.mjs`, and
   `npx tsc --noEmit` and `npx expo lint` in `mobile/`.

See `COMPONENT_PLAN.md` for what exists and what comes next.
