# soloyolo design system

The design reference for the phone app, for a designer or engineer starting on it. The code is the source of truth:
values live in `packages/design-system/src/tokens/index.ts`, motion helpers in `src/motion/`, parts in
`src/components` and `src/blocks`. The live catalog is in the app at Sources → Design system (`/design`), in light
and dark. Every screen and state is listed at Sources → Every screen (`/screens`).

Contents

1. What soloyolo should feel like
2. Layout
3. Type
4. Colour
5. Shape and lines
6. Motion
7. Components and blocks
8. Voice
9. The gate
10. Decisions for Yash to review
11. Round log

## 1. What soloyolo should feel like

soloyolo reads your chats and each morning shows the one to three things you said you'd do, or are waiting on,
that matter today. Anything quiet for a few days is assumed done. It is a nudge, not a backlog.

**Calm.** Nothing shouts. One accent, soft shadows, motion that settles without bounce, one haptic per gesture.
The app is about the things you owe people, which is already a source of stress; the interface should lower it.

**One thing at a time.** Today holds at most three cards. The check-in asks about one quiet promise at a time.
A setup step opens only the step you're on. A screen has one primary action. Fewer choices on screen means the
right one gets made.

**Words before chrome.** A promise is a sentence ("You said you'd send Rohan the rent agreement scan"), set in a
serif so it reads like writing. Icons, badges and borders come after the words, and only when the words need them.

**soloyolo suggests, you decide.** It never closes, merges or sends anything on its own. A settled payment shows
as a suggestion with one action; a likely duplicate person asks "Same person?"; a nudge opens WhatsApp with the
text filled in and you press Send. Trust depends on the app never acting behind your back.

**Act first, ask after.** An action is saved the moment you take it, with Undo in the toast. A reason, if asked
for at all, comes after and can be skipped. Nothing stands between you and the thing you meant to do.

**People look like people.** Each person is a gradient orb with their initials, picked from the name so they always
look the same. Quotes keep their Hinglish and their emoji as written. The app never turns a friend into a
reliability score: no streaks, no goals.

**It works everywhere it ships.** Android with animations off, reduced motion, small phones and dark mode are part
of the design, not edge cases. The CI emulator runs with animations disabled on purpose.

## 2. Layout

Space sits on a 4 point grid (`space`: 2, 4, 8, 12, 16, 20, 24, 32, 40). Gaps between siblings come from the
parent's `gap`, never from margins on the children. Screens read the named `layout` tokens, so one change moves
every screen the same way.

| Token | Value | What it is |
|---|---|---|
| `layout.gutter` | 20 | The page column. Titles, section labels, cards and row content all start here |
| `layout.sectionGap` | 24 | Between two sections of a screen |
| `layout.cardPadding` | 20 | Inside a card (Surface card, CheckInCard, InsightCard) |
| `layout.groupPadding` | 16 | Inside a grouped list's rows (KeyValueList, NavRow, EdgeRow in a SectionCard) and a setup step (OnboardingStep). Rows are denser than a card |
| `layout.cardGap` | 12 | Between cards in a list |
| `layout.rowPaddingX` / `rowPaddingY` | 20 / 12 | A list row runs edge to edge; its content sits on the gutter |
| `layout.stackGap` | 12 | Between the parts inside a card |
| `layout.tight` | 4 | A title and its subtitle |
| `layout.tabBarClearance` | 128 | Empty room at the end of a tab's scroller, so the last row clears the floating tab bar |
| `layout.toastOffset` | 72 | How far a toast sits above the bottom inset, over the tab bar |
| `size.touch` | 44 | The smallest thing a finger has to hit. Smaller visuals (a 32 high button, a 24 high chip) get hitSlop to reach it |

Fixed control heights: small 32, regular 44 (`size.control`). The top bar is 52, the tab bar 64.

One screen's column, Today (top to bottom, as `mobile/src/app/(tabs)/index.tsx` builds it):

```
|<20>|                                       |<20>|
|    o TUESDAY, 16 DECEMBER        label     |    |
|    Good morning,                 headline  |    |
|    you have three things to do today.      |    |
|                                            |    |  24 (the header's own bottom)
|    +------------------------------------+  |    |
|    |<20> PromiseCard, radius 28     <20>|  |    |  card padding 20
|    +------------------------------------+  |    |
|                                            |    |  12 card gap
|    +------------------------------------+  |    |
|    |     PromiseCard                    |  |    |
|    +------------------------------------+  |    |
|    Swipe left when it's done...  small     |    |
|                                            |    |  24 section gap
|    STILL ON? · 2                 label     |    |
|    +------------------------------------+  |    |
|    |     Went quiet  (CheckInCard)      |  |    |
|    +------------------------------------+  |    |
|                                            |    |  24
|    QUIET · ASSUMED DONE                    |    |
|    +---------------- QuietPile, 18 -----+  |    |
|                                            |    |  128 tab bar clearance
|          ( floating tab bar, 64 high )          |
```

A list row is the exception to the column: its pressed fill runs to the screen edge, and its content starts at 20
because `rowPaddingX` equals the gutter.

## 3. Type

Two faces. The platform sans for the interface, nothing to download. Newsreader, a bundled editorial serif, for what
should read like writing: screen titles, a person's name on their page, the greeting and promise sentences. Card
headings, names in lists, numbers and buttons stay sans. The serif variants are listed in `serifVariants`; nothing
else may use it, and no screen sets `fontFamily`.

| Variant | Size / line | Weight | Face | When |
|---|---|---|---|---|
| `display` | 50 / 54 | 500 | serif | Reserved for one huge number or date. Today now sets its date as a `label`, so only the catalog uses it |
| `title` | 34 / 39 | 500 | serif | A screen's title (PageTitle, Screen.Header), a person's name (PersonHeader), the insight headline |
| `headline` | 28 / 33 | 400 | serif | The greeting on Today, the week in a sentence (WeekReview), the import's running count |
| `heading` | 24 / 30 | 700 | sans | A result screen's title (StatusScreen), a big number |
| `headingSmall` | 20 / 26 | 700 | sans | Sheet and dialog titles, a stat tile's number |
| `sentence` | 22 / 29 | 400 | serif | A promise on a card |
| `subheading` | 17 / 22 | 600 | sans | A card's or row's title |
| `bodyLarge` | 17 / 22 | 400 | sans | Menu rows, typed text in fields |
| `sentenceSmall` | 17 / 22 | 400 | serif | A promise in a row |
| `body` | 15 / 21 | 400 | sans | Default reading text |
| `bodyStrong` | 15 / 21 | 600 | sans | A row's name, a value that matters |
| `small` | 13 / 18 | 400 | sans | Secondary lines under a title |
| `smallStrong` | 13 / 18 | 600 | sans | Names over a card, a card's eyebrow |
| `caption` | 12 / 16 | 500 | sans | Times at a row's edge, hints |
| `captionStrong` | 12 / 16 | 600 | sans | Chip labels, counts |
| `label` | 11 / 14 | 600, tracked 1.2 | sans | Uppercase section labels, the only uppercase in the app |
| `code` | 30 / 36 | 700, tracked 4 | sans | A pairing code read across to another screen |

Hierarchy rules:

- **Size before weight.** Make the important thing bigger first. Reach for a heavier weight only when the size step
  is already taken.
- **One bold per card.** A card has one strong element (the name, or the number). Two bolds side by side cancel out.
- **One step at a time.** A subtitle sits one or two steps under its title, not four.
- **Tone is the third lever.** Primary, secondary and tertiary text colours separate a time or a hint from its
  title without changing size.
- Screens never set `fontSize`, `lineHeight`, `fontWeight` or `letterSpacing`. A missing size is added to `type`.

## 4. Colour

Two layers. `palette` holds raw scales named by hue and step, and components never use it. The semantic tokens
name what a colour is for, once per theme, and are read through `useTheme().color`.

| Role | Tokens | Light / dark in short |
|---|---|---|
| The page | `background`, `wash`, `glowWarm`, `glowCool` | Warm paper, never pure white / warm near black, never blue black |
| Things on the page | `surface`, `surfaceRaised`, `surfaceFloating`, `surfaceFloatingOpaque` | White cards on the paper; raised fills for chips, fields and pressed rows; frosted bars (opaque on Android, where blur draws nothing) |
| Text | `textPrimary`, `textSecondary`, `textTertiary` | Three steps of ink |
| Lines | `border`, `texture` | Hairlines; the dot grid |
| Urgent | `accent`, `accentText`, `accentSoft` | Marigold |
| Swipe outcomes | `success` (Done), `later` (Still on), `neutralAction` (Not needed), `danger` | Green, violet, stone, red, each only on its own action |
| States | `successText`, `successSoft`, `danger*`, `info*` | Text twins and soft fills for banners and chips |
| The one action a card exists for | `warmFrom`, `warmTo`, `onWarm` | Amber gradient pill with dark text in both themes |
| Counts that belong together | `series1` to `series3` | Sun, tangerine, orchid (SplitBar, numbered parts) |
| Gradients with a single job | `underlineFrom/To`, `insightFrom/To`, `cardWarmFrom/To` | The underline under a promise's parts, the insight headline, the insight card |
| Layers | `scrim`, `shadow`, `inverse`, `onInverse`, `onColor` | Behind sheets, menus and dialogs; shadows; the selected tab and primary buttons |
| Fixed in both themes | `qrInk`, `qrPaper`, `deviceInk` | A QR code is dark on white or cameras miss it; the web preview's phone frame |

Rules:

- **The accent is for urgency, never decoration.** Marigold marks a due date, someone chasing, and the owed words in
  a sentence. If it is on screen, something needs you. A second accent colour is not planned.
- **One exception: the toast's Undo.** It is marigold (`accent`) on the dark toast, because there it is the only
  thing that reads as a button and it has five seconds to be found.
- **Status colours live on their action.** Green means Done and appears where Done happens. A Toggle that is on uses
  the inverse fill, not green, because green would read as Done.
- **Text on a coloured fill uses its darker twin** (`accentText`, `successText`, `dangerText`) so it reads on paper.
- **Both themes or neither.** A new colour is added as a semantic token in `light` and `dark` at once.
- **People orbs** come from the fixed `orbs` list of hue pairs, chosen by name. They are the only per person colour.

## 5. Shape and lines

Radius grows with the object.

| Token | Value | Used for, in the code today |
|---|---|---|
| `radius.xs` | 2 | Rails and bars: the quote bar on a card and in the source tooltip, progress bars, a timeline bubble's corner against its rail |
| `radius.sm` | 6 | Not used by any part today |
| `radius.md` | 10 | Strips: SplitBar, ReviewStrip, the catalog's colour swatches |
| `radius.lg` | 14 | Fields, toasts, stat tiles, the source tooltip, message bubbles, the QR code, the pairing code, the boxes inside a setup step and a check-in card |
| `radius.xl` | 18 | Grouped lists and things that hold rows: SectionCard, OptionList, ReasonSheet's list, ActionMenu, Banner, InlineError, QuietPile, a source's icon tile |
| `radius.card` | 28 | Cards: PromiseCard, CheckInCard, InsightCard, WeekReview, EmptyState, ConfirmDialog, a sheet's top corners |
| `radius.pill` | 999 | Buttons, chips, toggles, the tab bar and its pill |

Strokes (`stroke`): `hairline` separates; `thin` (1) draws an outline you should notice, such as a dashed
placeholder or a focused field; `thick` (2) is a rule with weight, such as the quote bar.

Shadows only on things that float: cards on the paper (`shadow.card`), the tab bar, menus, dialogs, toasts and the source tooltip
(`shadow.floating`), and small controls that sit raised (`shadow.control`: a toggle's knob, a segment's thumb). Lists
sit flat on the paper.

When a divider is allowed:

- Between rows of one group, as `ListRow`'s own hairline. Never under a group's last row: pass `divider={false}`
  (ListRow, PromiseRow) or `last` (SourceRow), since the group's edge already closes it.
- Between two sections that are actually different, with `<Divider />`. Never next to a section gap: 24 points of
  space already separate the sections, and a line there doubles the break.
- Never a border on both a row and its container, and never a card inside a card.

## 6. Motion

Quick and calm. Every value is a token; `ease.*` wraps the curves for Reanimated, `haptic.*` is the haptics map, and
`Press` is the press.

Durations (`motion`, ms):

| Token | ms | For |
|---|---|---|
| `press` | 100 | A press going in |
| `fast` | 160 | Small things: a toggle, an icon swap, a dialog or menu arriving, a scrim fading in |
| `base` | 220 | Cards leaving, tabs, a toast leaving, a fade between two states |
| `move` | 250 | Rows closing the gap a removed row left |
| `flight` | 310 | The avatar arcing into the Undo toast |
| `slow` | 400 | Sheets |
| `stagger` | 40 | Between items arriving one after another |
| `shrink` | 200 | A held card drawing in before its menu opens |
| `roll` | 15 | Between digits of a count rolling over |
| `loaderBeat` / `loaderHold` | 450 / 150 | One hop of the waiting dots, and the rest between hops |
| `pulse` | 1600 | One ring of the working import stage; how long a jumped to message stays lit |
| `toast` / `toastUndo` | 3000 / 5000 | How long a toast stays without and with Undo |

Curves (`curve`, cubic bezier): `out` for entrances (fast start, long settle), `settle` for sheets and cards
landing, `move` for a list closing a gap, `focus` for in place changes and the loader dots, `exit` for leaving
(slow start, gone fast).

Springs (`spring`, for Reanimated's `withSpring`):

| Token | Values | Feel | For |
|---|---|---|---|
| `settle` | mass 1, stiffness 555, damping 47.1 | No bounce, about 280 ms | Sheets, toasts, cards stepping forward, a swipe snapping back |
| `press` | mass 1, stiffness 440, damping 42 | No bounce, about 320 ms | A press coming back out |
| `pop` | mass 1, stiffness 440, damping 24 | About 11% overshoot | A threshold crossed, a count arriving. Never on layout |
| `menu` | dampingRatio 0.78, duration 280 | Perceptual | The hold menu opening |
| `dismiss` | dampingRatio 0.92, duration 233 | Perceptual, seeded with the finger's speed | A sheet flicked away |

Two spring rules. A physics spring always writes `mass: 1`, because Reanimated defaults mass to 4 and the spring
would crawl. A duration spring's duration is perceptual and runs about 1.5 times longer in real time, so a Telegram
value in seconds ports as seconds × 1000 / 1.5 (Telegram's 0.42 s menu is 280 here). Telegram's overdamped mass 3
spring is never ported.

Scales (`scale`): press 0.97; menus and dialogs grow from 0.95; a toast from 0.96; a pop goes 0.8 to 1.1 to 1; a swipe
icon from 0.65 and pops to 1.1; the source tooltip from 0.6; the import ring widens to 2.4; the flying avatar
squashes to 1.07 by 0.91 on landing.

Gesture thresholds (`gesture`, points): a row swipe commits at 75; the check-in deck skips at 70 or 500 pt/s, tilting
0.12 rad per card width; a sheet closes past 10% of its height or faster than 300 pt/s; a press becomes a hold at
350 ms, and the held card narrows by 15; a finger slid 12 onto a menu row arms it and 5 back disarms it; a failed
thing shakes 4 side to side; the Done flight's arc is 0.32 of its distance, clamped to 38 to 100.

Haptics (`haptic`), one buzz per gesture, at the moment it means something:

| Call | Kind | When |
|---|---|---|
| `haptic.hold()` | Medium impact | A hold opened a menu |
| `haptic.tick()` | Selection | A swipe crossed its commit line, or the finger slid onto another menu row |
| `haptic.success()` | Success | Done, and only Done, when the flying avatar lands on its Undo |
| `haptic.error()` | Error | An action failed, with a 4 point shake |

Releasing a swipe never buzzes; the tick at the line already said it. Snooze, Not needed and Still on are silent.

The rules:

- **Nothing enters from opacity 0, anywhere.** On an Android with animations off, a layout animation can stop at
  its first frame, and a fade stopped there leaves the thing invisible, sometimes over a scrim that eats every tap.
  Entrances move position or scale instead (`riseIn`, `arrive`). A thing may fade as it leaves. A scrim may fade in
  on its own layer, beside the menu or dialog rather than around it, so a stalled fade only leaves the scrim clear.
  That layer is the shared `Scrim`: it fades over `motion.fast` on a timing on a shared value, never a layout
  animation, and under reduced motion it starts at full strength. A sheet's scrim is its own and thins as the sheet
  is dragged down.
  A rolling digit or a pulsing ring starts at muted strength, never from nothing.
- **Reduced motion turns movement off; state still changes.** Every animation checks `useReducedMotion()` or uses
  `ReduceMotion.System`. Press keeps its pressed style but doesn't scale; the Done avatar is simply there; sheets
  follow the finger but never animate.
- **Nothing that answers a touch runs past 400 ms.** Two named exceptions: the Done flight (310 ms plus its landing,
  about 460 ms end to end) and idle loops on screens that are waiting (loader dots, skeleton breathing, the import
  ring).
- **Pops never move layout.** Overshoot is for an icon or a count, never for something other things sit against.

The twelve motion ideas, from Telegram's clients and the designers channel (research in the round 1b notes):

| # | Idea | What moves | Where it lives |
|---|---|---|---|
| 1 | Tokens and the fade fix | All values above; entrances stop starting at opacity 0 | `tokens/index.ts`, `components/Motion`, `components/Toast` |
| 2 | Press that gives | Scale to 0.97 over 100 ms, back on `spring.press` | `motion/Press.tsx`; Button, Surface, chips |
| 3 | Rows close the gap | Rows below slide up over 250 ms on `curve.move`; the leaving row fades over 220 | `useGapMotion` in `mobile/src/lib/marks.ts`; Today, All, a person |
| 4 | Swipe tells you before you let go | Icon grows from 0.65 with the drag, pops with one tick at 75 | `components/SwipeRow` |
| 5 | Toast rises, leaves fast | Up 16 from 0.96 on `spring.settle`, out over 220; stays 5 s with Undo, 3 s without | `components/Toast/Toast.tsx` |
| 6 | Check-in deck steps forward | The card behind springs to the front; a sideways drag can only Skip, with tilt | `blocks/CheckInCard.tsx` |
| 7 | Done flies to its Undo | The avatar arcs into the toast over 310 ms, squashes and buzzes Success | `components/Toast/Flight.tsx` |
| 8 | Counts roll | Only changed digits move, 0.4 of a line, 15 ms apart | `components/RollingNumber`; QuietPile, ImportProgress |
| 9 | Waiting shows work | Loader dots hop; the working import stage pulses; done stages pop | `components/Motion` (Loader), `blocks/ImportProgress.tsx`, `components/Skeleton` |
| 10 | Sheets flick away | Past 10% or 300 pt/s it carries on down at the finger's speed | `components/BottomSheet` |
| 11 | Hold, slide, release | The held card draws in by 15, the menu opens, slide onto a row and let go to run it | `blocks/PromiseCard.tsx`, `components/ActionMenu` |
| 12 | The phrase opens its source | A tooltip with the quote grows from the touch, 0.6 to 1 on `spring.pop` | `components/SourceTooltip`, `PromiseSentence showSource` (opt in) |

## 7. Components and blocks

Use a block if one fits, compose components if not, add a component if neither. A screen that hand builds a card,
a row or a tab bar is a bug. Import everything from `@soloyolo/design-system`, never from inside it.

**Foundations.** `Text` (all text, by variant and tone). `GradientText` (one phrase per screen filled with a
gradient, the insight headline). `Stack` and `Row` (layout with `gap`). `Surface` (anything that sits on the page as
an object: card, outline, raised, dashed). `Divider`. `DotGrid` (the dotted paper behind Today's header, nowhere
else). `Icon` and `NetworkIcon` (an allow list of Ionicons). `Press` (everything you can tap).

**Actions.** `Button` (primary, secondary, ghost, danger, warm, soft; sm and md). `IconButton`. `Toggle`.
`ActionMenu` (a hold's actions, with the held thing lifted above them).

**Choosing.** `ChipGroup` filters a list with a few short words. `SegmentedControl` switches two to four views of
the same thing. `Tabs` switch between different content. `OptionList` is a choice that needs a line of explanation,
with soloyolo's own pick marked. `ReasonSheet` asks why, after an action.

**Lists and groups.** `ListRow` (every list row: lead, words, trailing time or chevron). `SectionLabel`.
`SectionCard` with `KeyValueList` or `NavList`/`NavRow` (a titled group on the paper). A SectionCard's title has no
padding of its own: it sits on the page gutter, the same edge as every `SectionLabel`, and only the rows inside the
card are inset (`layout.groupPadding`). `SwipeRow`. `StatTile` and `StatRow`. `SplitBar`. `Avatar` and `Facepile`.
`Badge`, `Chip` and `ReasonChips`, `StatusBadge` (the only place a state gets its word and colour).

**Input and setup.** `TextField`, `SearchField`, `KeywordField`, `StepHeader` ("Step 2 of 3" and its bar), `QRCode`.

**Feedback.** `Toast`, `ToastProvider` and `useToast` (what happened a moment ago, with Undo in marigold, the one
accent exception). `Banner` (a state worth knowing before reading the screen). `ReviewStrip` (soloyolo isn't sure,
you confirm). `InlineError` (one section failed). `EmptyState`. `Skeleton`, `CardSkeleton`, `RowSkeleton`. `Loader`,
`RollingNumber`, `CountUp`, `FadeIn`, `Stagger`. `SourceTooltip`.

**Layers.** `BottomSheet` (a secondary choice or picker). `ConfirmDialog` (a decision that is hard to undo). Two
shared parts sit under them and aren't exported: `Overlay`, the layer that sheets, dialogs, the hold menu and the
source tooltip sit on (a transparent Modal, or a portal into the phone frame on the web), and `Scrim`, the dim layer
under `ActionMenu` and `ConfirmDialog`. Scrim fades in on a timing (`motion.fast`), never a layout animation, so it
can't stall clear, and a tap on it closes. BottomSheet draws its own scrim, which thins as the sheet is dragged down.

**Screen blocks.** `Screen` with `Header`, `Body`, `Footer`. `StatusScreen` (a result: imported, failed, waiting).
`Wash`, `TopBar`, `useScrollChrome` (scroll chrome). `PageTitle`. `FloatingTabBar`.

**Content blocks.** `TodayHeader`, `PromiseCard`, `PromiseRow`, `PromiseSentence`, `PromiseParts`, `CheckInCard`,
`InsightCard`, `QuietPile`, `PersonHeader`, `PersonRow`, `TimelineEvent`, `EdgeRow`, `SourceRow`,
`MergeSuggestion`, `NudgeSheet`, `OnboardingStep` and `PairingCode`, `ImportProgress`, `ReadTicks`, `WeekReview`.

Which one:

| If you need | Use | Not |
|---|---|---|
| Something tappable | `Press` (a screen can't import react-native's `Pressable`; lint fails it) | `Pressable`, which the package uses only for the invisible tap catchers in a scrim and around the source tooltip |
| A tappable card or button | `Press` at its default 0.97 scale | |
| A tappable full width row | `ListRow`, which is `Press` with `pressScale={1}` and a fill | A row that shrinks |
| A row in a list | `ListRow` (or a block built on it) | `Surface`, which is an object on the page, not a line in a list |
| An object on the page | `Surface` | A hand built View with a shadow |
| A secondary choice or picker | `BottomSheet` | A dialog |
| A decision that destroys or is hard to undo | `ConfirmDialog`, button repeating the object ("Unlink WhatsApp") | A sheet, or Yes and Confirm |
| Why, after the fact | `ReasonSheet`, with Skip | A reason asked before the action |
| What happened a moment ago | `Toast` | A banner |
| A state that affects the whole screen | `Banner` | A toast |
| One section that failed | `InlineError` | A whole failed screen |
| A whole screen that failed or finished | `StatusScreen` | A hand built centred icon |
| A count on a screen | `RollingNumber` (shows the number at once, rolls changes) | `CountUp`, which recounts from 0 and is for the catalog |
| Loading | `CardSkeleton` or `RowSkeleton` at the size of what's coming | A blank screen or a spinner in the middle |
| A tab or the person page | Scroll chrome: `Animated.ScrollView` with `useScrollChrome()`, `<Wash />` first, `<TopBar>` last | |
| A pushed task or form screen | `Screen` with `Header`, `Body` and one primary action in `Footer` | |

A new state of a promise is added to `STATUS` in StatusBadge and nowhere else; screens call `statusOf(item)`.

## 8. Voice

Plain, warm, specific. The app talks like a friend who remembers, not a task manager. Second person for you, first
names for them. soloyolo never says "we".

| Rule | Good | Bad |
|---|---|---|
| Promises are sentences | You said you'd send Rohan the rent agreement scan | Task: rent agreement |
| Sentence case | Pair Telegram | Pair Telegram Chats |
| Buttons are verb first, at most three words | Open sources | Sources settings page |
| Destructive buttons repeat the object | Unlink WhatsApp | Yes / Confirm |
| Toasts are object and state | Marked done | Success! Your item was updated |
| Errors name the object, the problem, the next step | Couldn't save that. Is soloyolo running on your Mac? | Something went wrong |
| Empty states say what's missing and what happens next | Nothing you said you'd do needs you today. | No items |
| Banners: state, then impact | WhatsApp isn't syncing. New promises won't show up until your Mac syncs again. | Sync error |
| Loading says what's happening | Reading your chats... | Loading |
| Status chips are at most two words | On hold | Currently paused by user |
| A done step says what it brought in | 5,602 messages | Completed |
| No dashes, semicolons or exclamation marks | Read 9 chats. 4 new promises found. | Read 9 chats; 4 new promises found! |
| No "just", "simply", "oops", "magic" | Tap a quote to open the chat | Just tap a quote |
| Numbers as words in the greeting, digits elsewhere | you have three things to do today · 4 new promises | you have 3 things to do today |
| People's words stay as written | "kal bhej dunga" | "I'll send it tomorrow" |
| No emoji in the interface | Marked done | Marked done ✅ |

Time:

- **Short at a row's edge.** "4m", "2h", "6d" in a caption, from `ago()`.
- **"ago" in a sentence.** "said 6d ago", "You last talked 2d ago", "synced 4 min ago" (`formatRelative` for
  sources).
- **A date after seven days.** "Dec 11", not "12d" (`ago()` and `agoText()` in `blocks/types.ts`, through
  `formatDate`). A date never takes "ago".
- **When something comes back,** by the calendar: "back tomorrow", "back Thu 18", "back Thu 15 Jan" (`formatBack`).

## 9. The gate

`node packages/design-system/scripts/check.mjs` (or `npm run check -w @soloyolo/design-system`) walks the package
and `mobile/src` and fails on:

| Rule | Example it rejects | Do instead |
|---|---|---|
| Raw colour | `'#fff'`, `rgba(` | `t.color.*`, or add a semantic token |
| Type outside the scale | `fontSize: 14` | `<Text variant>`, or add a step to `type` |
| Raw spacing | `padding: 14`, `gap: 6` | `t.space`, `t.layout`, `t.size` |
| Raw radius | `borderRadius: 12` | `t.radius` |
| Arithmetic on a token | `t.space.md + 2` | Pick the step, or add a named size |
| Raw border width | `borderWidth: 1` | `t.stroke` |
| Raw duration | `duration: 300`, `.delay(80)` | `t.motion` |

Comments don't count. A line that has to break a rule says why with `// ds-allow: <reason>` on that line. A file
that isn't app UI says `// ds-allow-file: <reason>` in its first five lines. Colours have no escape hatch.

When an allow is acceptable: a value that is truly geometric (an optical 1 point nudge to line text up with an icon,
an SVG's own geometry, a dot's half size radius), or an instant set that is not an animation (FloatingTabBar's
`duration: 0` that sets a tab's icon at the start of its pop). The only file allowed today is the web preview's phone frame,
`mobile/src/lib/device-frame.web.tsx`. "It looked better at 14" is not a reason; snap to the scale or add a token.

ESLint (`mobile/eslint.config.js`) adds rules for screens: no `Text`, `TextInput`, `Pressable`, `Touchable*`,
`Button` or `Switch` from react-native; no icons, gradients or the swipeable imported directly; no imports from
inside the package; no hex or rgba literals; no `fontFamily`.

CI (`.github/workflows/ci.yml`, job "mobile") runs on every PR and on main: `npm ci`, the gate, `npx tsc --noEmit`,
`npx expo lint`, and an iOS bundle export. Before you push, run locally:

```
node packages/design-system/scripts/check.mjs
cd mobile && npx tsc --noEmit --noUnusedLocals && npx eslint src
```

The emulator flows (`.github/workflows/mobile-e2e.yml`) run on every PR that touches `mobile/` or `packages/`,
and on main. They build a release APK for x86_64, start an Android 14 emulator with animations disabled, and run
every Maestro flow in `mobile/.maestro` (28 today, `01_connect` to `29_merge_with`) on the built in demo data, so
the same people and promises show every time. Flows tap visible words, accessibility labels and test IDs: grep
`mobile/.maestro` before changing any of them, and update every flow that uses a word you change. To run them on
your own phone, see `mobile/.maestro/README.md`.

Screenshots from a run: they are in the run's `maestro-results` artifact, and every one is also printed into the
log as a small JPEG between `=== SHOT <name>` and `=== END`, for when the artifact can't be downloaded. To get
them back:

```
gh api repos/OWNER/REPO/actions/jobs/JOB_ID/logs > e2e.log
python3 scripts/screens-from-log.py e2e.log shots/
```

The run's summary page lists each flow as passed or failed with its time.

## 10. Decisions for Yash to review

Each was made to keep work moving and can be changed in one place.

**Layout and shape**

- The page column is 20 for everything (cards were at 16 while titles were at 20). `layout.gutter`.
- The section gap is 24 everywhere (screens had 16 to 28). `layout.sectionGap`.
- Small controls are 32 high, regular controls 44. `size.control`.
- Grouped lists use radius 18, cards 28. `radius.xl`, `radius.card`.
- The pairing code has its own type step, `code` (30 / 36, tracked 4).

**Motion**

- Press scales to 0.97. Rows and list items only tint; they don't scale.
- Scrims behind sheets, menus and dialogs still fade in, on their own layer, on a shared value timing (`Scrim`), not
  a layout animation. A layout animation stalled on the emulator and left the hold menu's scrim clear.
- The toast's Undo stays marigold. It is the one exception to "accent for urgency": on the dark toast it is the only
  thing that reads as a button, and it has five seconds to be found.
- A swipe snaps back on `spring.settle`, because the swipe library only takes a spring.
- The week review's counts stay as words ("five things"), so they don't roll.

**Screens and features**

- The check-in card's heading is "Went quiet", under the section label "Still on? · N". The card doesn't repeat an
  "N more" count; the label already shows it.
- The source tooltip is built but off on cards (`showSource` is opt in), because tapping the sentence already opens
  the row's sheet in two flows. It is meant for places where the sentence isn't the tap target.
- The settled matcher ships off (`--settled` or `SOLOYOLO_SETTLED=1`). It found no false matches on the eval data,
  but that data has no repeated asks, so its precision on the real job is unmeasured.
- No third snooze question. The second snooze asks "Still on, or let it go?" and that is the last question.
- When two people merge, their private notes merge too; Undo splits them back.
- The read pass keeps the line "Read 9 chats. 4 new promises found." with "Show each chat" under it.
- Pushed task and form screens (welcome, import, pair, merges, week, every screen) use `Screen` chrome: a fixed
  header with back, a scrolling body, a footer with one primary action. Tabs and the person page use scroll chrome.
- Time format: short at a row's edge ("6d"), "ago" in sentences ("said 6d ago"), a date after seven days
  ("Dec 11"), month first, everywhere a date shows. With a weekday it is "Thu, Dec 18" (`formatDay`); a due date the
  store keeps as "2026-12-18" reads "today", "tomorrow" or "Dec 18" (`formatDue`).
- A field's label and hint sit on the field's outer edge, with the title above them; only the typed text is inset.
- Loader labels end without "...": the dots beside them already say it's working.
- The server's "close" reason shows as "you talk often".
- In the demo, Open chat stays off. A made-up number could be a real stranger's, so demo people show a masked one.
- Section labels share the page's gutter everywhere. SectionCard titles moved from 36 (over the rows' content) to 20,
  so a screen that has both a SectionLabel and a SectionCard draws its labels on one edge.
- The nudge opens WhatsApp's chat picker with the words filled in when soloyolo has no number for the person. It
  only uses a real number (a JID on `s.whatsapp.net` or `c.us`), never a privacy id.
- A muted chat is never sent to a model, by the read pass or the closure pass, except its messages that say one of
  the words you kept. The closure pass used to send muted chats with `--other-chats`; that changed in round 4.

**Open, found and not changed**

- WhatsApp's `?text=` prefill is untested on real phones.
- The nudge sheet shows each draft in full twice (the option and the field). Capping the option at two lines needs a
  `numberOfLines` prop on OptionList.
- Undoing a merge restores both notes as they were, so an edit to the combined note after the merge is lost.
- After "Same person as", Back can lead to the merged away person's page, which says they aren't in soloyolo.
- Welcome can show up to three primary buttons at once. "Read with Claude" could be secondary.

## 11. Round log

**Round 1: tokens and cleanup.** New tokens for layout, stroke, size, opacity, motion curves, springs, scales,
gestures and haptics, and a `motion/` module with `Press`, `ease` and `haptic`. The gate grew to cover the app as
well as the package, and found 214 places that went around the tokens. Five cold reviewers moved about 60 files
onto the tokens and fixed all 214. The E2E workflow started printing screenshots into its log.

**Round 1b: motion and features built.** The twelve motion ideas from Telegram's clients and the designers
channel, on the new tokens, with one buzz per gesture and nothing entering from zero. Then the feature ideas: jump to
the message, nudge drafts, track this, the read pass that shows its work, voice note chips, snooze with a date and a
memory, private notes, the settled matcher, money beyond rupees, mute with keywords, same person as, and real snooze
options on Today. New Maestro flows 20 to 29 and 23 new server tests.

**Round 2: four cold reviewers.** Each took a set of screens, judged them against this system as someone seeing the
app for the first time, and fixed what was off: spacing and edges, hierarchy, doubled lines, inconsistent rows and
dates, words, motion. About 60 fixes. What needed a decision went to the list above.

**Round 3: decided fixes.** The decisions from round 2 applied across the app, new tokens for the last raw values
(`shadow.control`, `opacity.stackStep`, `size.noteField`, `size.splitMin`, `layout.groupPadding`), and this document.

**Round 4: correctness.** Three cold reviewers read the server, the app's feature logic and the motion code for
real bugs, not looks. About 20 fixed, each server fix with a test: snoozes from before the upgrade still count, two
processes can migrate an old database at once, Undo takes back the right mark, expired notes don't come back
through a merge, a dollar item isn't closed by a rupee SMS, the closure pass leaves muted chats out. In the app:
sheets and questions wait for the menu to close first (iOS), the nudge never uses a WhatsApp privacy id as a number,
a note typed and left isn't overwritten by its older copy, the demo moves notes on a merge, a sheet caught while
closing can't get stuck, an Undo before the avatar lands gives no success buzz, a word typed but not kept still
mutes, and mute shows a toast when it fails.

**Round 5: fresh eyes, and a stalled scrim.** The emulator screenshots of the motion branch showed the hold menu with
no dim layer: the scrim's layout animation had stopped at its first frame. One `Scrim` component now fades on a
shared value, fixed on all three branches. Three new cold reviewers fixed about 30 more slips: the gap under the
person tabs differed by tab, merge cards sat a section apart, the check-in question was a bold sans heading instead
of a promise sentence, marigold was used as decoration in five places, section labels sat on two edges, Sources
showed shell commands, dates used the phone's locale on one screen.

**Round 6: doc against code, and a cold look at the screens.** A reviewer checked this document and the package
README against the code and fixed about 20 wrong names, values and lists, including every export now listed in the
README. A second reviewer looked at 33 emulator screenshots with no context and listed 20 problems; 11 are fixed:
the summary sentence numbers its parts in reading order, a demo item that said both "overdue" and "no date said",
"Show each chat" as a real button, the "close" chip in plain words, field labels on their field's edge, a
description on every snooze option, the "Went quiet" card left aligned, loader labels without trailing dots, the
second snooze question worded like its buttons, dates month first everywhere, and "Closest first" said once on
People. The hold menu on Today now stops above the floating tab bar (`aboveTabBar`). Six emulator flows that had never run fully were fixed (timing, scroll, and how they find the screen list).
PR 10's section titles were indented by a card's padding; that is fixed on PR 10 and carried up. Left: "Mac" in copy
on the phone (it is where soloyolo runs), the week review counting a settled
item as closed, and the "So far" chart's colours for Closed and On today being close.
