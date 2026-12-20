// The design system's catalog: every token, component and block, live, in either theme.
// Like a Storybook that runs on the phone. Open it from Sources → Design system.
import {
  ActionMenu, AVATAR_SIZE, Avatar, Badge, Banner, BottomSheet, Button, CardSkeleton, CheckInCard, Chip, ChipGroup, ConfirmDialog, CountUp, Divider,
  DotGrid, EdgeRow, EmptyState, Facepile, FadeIn, FloatingTabBar, GradientText, Icon, IconButton, ImportProgress, InlineError, InsightCard, KeyValueList,
  KeywordField, ListRow, Loader, MergeSuggestion, NavList, NetworkIcon, NudgeSheet, OnboardingStep, OptionList, PageTitle, PairingCode, PersonHeader,
  PersonRow, Press, PromiseCard, PromiseParts, PromiseRow, PromiseSentence, QRCode, QuietPile, Quote, ReadTicks, ReasonChips, ReasonSheet, ReviewStrip,
  RollingNumber, Row, RowSkeleton, STATUS, Screen, SearchField, SectionCard, SectionLabel, SegmentedControl, Skeleton, SourceRow, SourceTooltip, SplitBar,
  Stack, Stagger, StatRow, StatTile, StatusBadge, StatusScreen, StepHeader, Surface, SwipeRow, Tabs, Text, TextField, ThemeProvider, TimelineEvent,
  Toggle, TodayHeader, TopBar, Wash, WeekReview, colors, ease, formatCompact, formatCount, formatDate, formatINR, formatRelative, haptic, plural, radius,
  space, type, useScrollChrome, useTheme, useToast, type PromiseItem, type ReadTick, type Scheme, type Status, type TabItem, type TouchPoint,
  type TypeVariant,
} from '@soloyolo/design-system'
import { useRouter } from 'expo-router'
import { useEffect, useState, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated, { useAnimatedStyle, useSharedValue, withTiming } from 'react-native-reanimated'
import { SafeAreaInsetsContext, useSafeAreaInsets } from 'react-native-safe-area-context'
import { REASONS } from '../lib/reasons'

const now = Date.now() / 1000
const SAMPLE: PromiseItem = {
  name: 'Rohan Mehta', owner: 'me', kind: 'promise', action: 'Send Rohan the rent agreement scan',
  source_text: 'Agreement ka scan bhej dena kal tak, broker maang raha hai', source_ts: now - 2 * 86400,
  networks: ['whatsapp'], reasons: ['asked again 3h ago', 'due tomorrow'], due: 'tomorrow',
}
const WAITING: PromiseItem = { ...SAMPLE, name: 'Priya Nair', owner: 'them', action: 'Share the hiring manager’s email', source_text: null, networks: ['linkedin'], reasons: ['overdue 1d'], due: null }
const QUIET: PromiseItem = { ...SAMPLE, name: 'Kabir Anand', action: 'Return Kabir’s tripod', source_text: 'Tripod wapas kab?', reasons: [], due: null, source_ts: now - 9 * 86400 }
const TICKS: ReadTick[] = [
  { key: 'a', name: 'Rohan Mehta', found: 1, failed: false }, { key: 'b', name: 'Ma', found: 0, failed: false },
  { key: 'c', name: 'Priya Nair', found: 2, failed: false }, { key: 'd', name: 'Work group', found: 0, failed: true },
]
const TABS: TabItem[] = [
  { key: 'today', label: 'Today', icon: 'sunny-outline', iconActive: 'sunny', dot: true }, { key: 'people', label: 'People', icon: 'people-outline', iconActive: 'people' },
  { key: 'all', label: 'All open', icon: 'albums-outline', iconActive: 'albums' }, { key: 'sources', label: 'Sources', icon: 'git-network-outline', iconActive: 'git-network' },
]
// Frames show whole screens inside the catalog, so they draw as if no status bar or home indicator were there.
const NO_INSETS = { top: 0, bottom: 0, left: 0, right: 0 }

function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  const t = useTheme()
  return (
    <View style={{ gap: t.space.lg }}>
      <View style={{ paddingHorizontal: t.layout.gutter, gap: t.layout.tight }}>
        <Text variant="heading">{title}</Text>
        {note ? <Text variant="small" tone="secondary">{note}</Text> : null}
      </View>
      <View style={{ gap: t.layout.sectionGap }}>{children}</View>
    </View>
  )
}

/** One named example, with a line on when to use it. `bleed` lets a full-width block run edge to edge (it brings its
 *  own margins); the name stays on the catalog's column either way. */
function Specimen({ name, note, bleed, children }: { name: string; note?: string; bleed?: boolean; children: ReactNode }) {
  const t = useTheme()
  return (
    <View style={{ paddingHorizontal: bleed ? 0 : t.layout.gutter, gap: t.space.sm }}>
      <View style={{ paddingHorizontal: bleed ? t.layout.gutter : 0, gap: t.layout.tight }}>
        <Text variant="label" tone="tertiary">{name}</Text>
        {note ? <Text variant="small" tone="secondary">{note}</Text> : null}
      </View>
      {children}
    </View>
  )
}

/** A whole screen, shrunk into a framed box on the catalog's column. */
function Frame({ height, children }: { height: number; children: ReactNode }) {
  const t = useTheme()
  return (
    <SafeAreaInsetsContext.Provider value={NO_INSETS}>
      <View style={{ height, borderRadius: t.radius.card, overflow: 'hidden', borderWidth: t.stroke.hairline, borderColor: t.color.border,
                     backgroundColor: t.color.background }}>
        {children}
      </View>
    </SafeAreaInsetsContext.Provider>
  )
}

/** A token group as name and value rows. */
function TokenList({ title, tokens, unit = '' }: { title: string; tokens: Record<string, number>; unit?: string }) {
  return (
    <SectionCard title={title}>
      <KeyValueList items={Object.entries(tokens).map(([k, v]) => ({ label: k, value: `${Number(v.toFixed(2))}${unit}` }))} />
    </SectionCard>
  )
}

/** Tokens whose values are groups (a curve's four points, a spring's settings), one row each. */
function TokenRows({ title, tokens }: { title: string; tokens: Record<string, readonly number[] | Record<string, number>> }) {
  return (
    <SectionCard title={title}>
      <KeyValueList items={Object.entries(tokens).map(([k, v]) => ({
        label: k, value: Array.isArray(v) ? v.join(', ') : Object.entries(v).map(([n, x]) => `${n} ${x}`).join(' · '),
      }))} />
    </SectionCard>
  )
}

/** size has nested steps (control.sm, dot.md); flattened to one row each. */
const flat = (o: Record<string, number | Record<string, number>>): Record<string, number> =>
  Object.fromEntries(Object.entries(o).flatMap(([k, v]) => (typeof v === 'number' ? [[k, v]] : Object.entries(v).map(([s, n]) => [`${k}.${s}`, n]))))

/** Every color token as a swatch, three to a row, filling the column. */
function Swatches() {
  const t = useTheme()
  const keys = Object.keys(colors.light) as (keyof typeof colors.light)[]
  const rows = Array.from({ length: Math.ceil(keys.length / 3) }, (_, i) => keys.slice(i * 3, i * 3 + 3))
  return (
    <View style={{ gap: t.space.md, paddingHorizontal: t.layout.gutter }}>
      {rows.map((row) => (
        <View key={row[0]} style={{ flexDirection: 'row', gap: t.space.md }}>
          {[0, 1, 2].map((i) => {
            const k = row[i]
            return (
              <View key={k ?? i} style={{ flex: 1, gap: t.space.xs }}>
                {k ? (
                  <>
                    <View style={{ height: t.size.control.md, borderRadius: t.radius.md, backgroundColor: t.color[k], borderWidth: t.stroke.hairline, borderColor: t.color.border }} />
                    <View>
                      <Text variant="caption" numberOfLines={1}>{k}</Text>
                      <Text variant="caption" tone="tertiary" numberOfLines={1}>{t.color[k]}</Text>
                    </View>
                  </>
                ) : null}
              </View>
            )
          })}
        </View>
      ))}
    </View>
  )
}

/** A dot crossing a track on one curve, over `motion.slow`, every time `run` changes. */
function CurveTrack({ name, run }: { name: keyof typeof ease; run: number }) {
  const t = useTheme()
  const [w, setW] = useState(0)
  const x = useSharedValue(0)
  const dot = t.size.dot.md
  useEffect(() => {
    if (!w) return
    x.value = 0
    x.value = withTiming(w - dot, { duration: t.motion.slow, easing: ease[name] })
  }, [run, w, x, dot, name, t.motion.slow])
  const move = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }] }))
  return (
    <Row gap="md">
      <Text variant="caption" tone="secondary" style={{ width: t.size.tile }}>{name}</Text>
      <View onLayout={(e) => setW(e.nativeEvent.layout.width)} style={{ flex: 1, height: dot, justifyContent: 'center' }}>
        <View style={{ height: t.stroke.hairline, backgroundColor: t.color.border }} />
        <Animated.View style={[{ position: 'absolute', left: 0, width: dot, height: dot, borderRadius: t.radius.pill, backgroundColor: t.color.textPrimary }, move]} />
      </View>
    </Row>
  )
}

/** Wash and TopBar in a small scroller of their own: scroll it to see the bar fill in and take the title. */
function ChromeDemo() {
  const t = useTheme()
  const chrome = useScrollChrome()
  return (
    <Frame height={260}>
      <Animated.ScrollView nestedScrollEnabled showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16}
                           contentContainerStyle={{ paddingTop: t.size.topBar, paddingBottom: t.space.huge }}>
        <Wash />
        <PageTitle title="People" subtitle="Everyone you talk to, with what you owe each other." />
        <View style={{ marginTop: t.space.md }}>
          {['Rohan Mehta', 'Ma', 'Priya Nair', 'Kabir Anand'].map((n) => <PersonRow key={n} name={n} networks={['whatsapp']} last={now - 3600} />)}
        </View>
      </Animated.ScrollView>
      <TopBar y={chrome.y} title="People" leading={<IconButton icon="chevron-back" label="Back in the sample" />} />
    </Frame>
  )
}

function Catalog() {
  const t = useTheme()
  const toast = useToast()
  const [tab, setTab] = useState<'a' | 'b'>('a')
  const [q, setQ] = useState('')
  const [sheet, setSheet] = useState(false)
  const [dialog, setDialog] = useState(false)
  const [why, setWhy] = useState(false)
  const [nudge, setNudge] = useState(false)
  const [chip, setChip] = useState<'all' | 'me' | 'them' | 'money'>('all')
  const [opt, setOpt] = useState<'1' | '3' | '7'>('3')
  const [replay, setReplay] = useState(0)
  const [on, setOn] = useState(true)
  const [range, setRange] = useState<'today' | 'week'>('today')
  const [note, setNote] = useState('')
  const [words, setWords] = useState(['rent'])
  const [menu, setMenu] = useState(false)
  const [read, setRead] = useState(5602)
  const [tip, setTip] = useState<TouchPoint | null>(null)
  const [dock, setDock] = useState('today')
  return (
    <View style={{ gap: t.space.huge }}>
      <Section title="Color" note="Semantic tokens: name what a color is for. Components never use raw hex.">
        <Swatches />
      </Section>
      <Section title="Type" note="The platform sans for UI; Newsreader for titles, the greeting and promise sentences. Hierarchy from size and weight.">
        {(Object.keys(type) as TypeVariant[]).map((v) => (
          <Specimen key={v} name={`${v} · ${type[v].fontSize}/${type[v].lineHeight} · ${type[v].fontWeight}`}>
            <Text variant={v} numberOfLines={1}>{v === 'display' ? '9' : v === 'code' ? '4F7K 2Q9X' : v.startsWith('sentence') ? 'You said you’d send the scan' : 'Good morning, three things'}</Text>
          </Specimen>
        ))}
      </Section>
      <Section title="Space and radius" note="A 4-point grid. Radius grows with the size of the object.">
        <Stack gap="sm" padX="xl">
          {(Object.keys(space) as (keyof typeof space)[]).filter((k) => space[k] > 0).map((k) => (
            <Row key={k} gap="md"><View style={{ width: space[k], height: t.space.md, backgroundColor: t.color.textTertiary, borderRadius: t.radius.xs }} /><Text variant="caption">{k} · {space[k]}</Text></Row>
          ))}
        </Stack>
        <Row gap="md" wrap padX="xl">
          {(Object.keys(radius) as (keyof typeof radius)[]).map((k) => (
            <View key={k} style={{ alignItems: 'center', gap: t.space.xs }}>
              <View style={{ width: t.size.tile, height: t.size.tile, borderRadius: Math.min(radius[k], t.radius.card), backgroundColor: t.color.surface,
                             borderWidth: t.stroke.thin, borderColor: t.color.border }} />
              <Text variant="caption">{k}</Text>
            </View>
          ))}
        </Row>
      </Section>
      <Section title="Spacing, stroke and size" note="Spacing with a job, line weights, the fixed sizes of parts, icon sizes, opacities and shadows. Screens read these by name, so one change moves every screen.">
        <Stack gap="lg">
          <TokenList title="layout" tokens={t.layout} />
          <TokenList title="stroke" tokens={t.stroke} />
          <TokenList title="size" tokens={flat(t.size)} />
          <TokenList title="iconSize" tokens={t.iconSize} />
          <TokenList title="opacity" tokens={t.opacity} />
          <TokenRows title="shadow" tokens={Object.fromEntries(Object.entries(t.shadow).map(([k, v]) => [k, { opacity: v.shadowOpacity, radius: v.shadowRadius, y: v.shadowOffset.height, elevation: v.elevation }]))} />
        </Stack>
      </Section>
      <Section title="Components" note="The parts every screen is made of.">
        <Specimen name="Button: primary · secondary · ghost · danger · warm · soft" note="One primary on a screen. Warm is for the single action a card exists for.">
          <Row gap="sm" wrap><Button label="Primary" variant="primary" /><Button label="Secondary" /><Button label="Ghost" variant="ghost" /><Button label="Delete" variant="danger" /></Row>
          <Row gap="sm" wrap><Button label="Still on" variant="warm" /><Button label="Soft" variant="soft" /></Row>
          <Row gap="sm" wrap><Button label="Small" size="sm" icon="checkmark" /><Button label="Loading" loading /><Button label="Disabled" disabled /><IconButton icon="chevron-down" label="Close sample" /></Row>
        </Specimen>
        <Specimen name="Press" note="Everything you can tap gives to 0.97 in 100 ms and springs back. A full-width row keeps its size and changes fill.">
          <Press accessibilityRole="button" accessibilityLabel="Press sample"
                 style={{ padding: t.layout.cardPadding, borderRadius: t.radius.xl, backgroundColor: t.color.surface, borderWidth: t.stroke.hairline, borderColor: t.color.border }}>
            <Text>Press and hold here</Text>
          </Press>
        </Specimen>
        <Specimen name="Chip and ReasonChips" note="Why an item is showing, two words at most. Urgent reasons are marigold.">
          <Row gap="sm" wrap><Chip label="neutral" /><Chip label="due tomorrow" tone="hot" /><Chip label="Synced" tone="success" /><Chip label="Failed" tone="danger" /><Chip label="New" tone="info" /></Row>
          <ReasonChips reasons={SAMPLE.reasons} />
        </Specimen>
        <Specimen name="Badge" note="A dot for something new, or a small count.">
          <Row gap="md"><Badge /><Badge count={3} /></Row>
        </Specimen>
        <Specimen name="Avatar sizes · Facepile" note="A person is a gradient orb with initials. The same name always gets the same colors.">
          <Row gap="md">{(Object.keys(AVATAR_SIZE) as (keyof typeof AVATAR_SIZE)[]).map((s) => <Avatar key={s} name="Rohan Mehta" size={s} />)}</Row>
          <Facepile names={['Kabir Anand', 'Arjun Sethi', 'Meera Iyer', 'Tanvi Rao']} />
        </Specimen>
        <Specimen name="Icon · NetworkIcon" note="A small allow-listed Ionicons set. NetworkIcon draws a chat app’s mark.">
          <Row gap="md" wrap>{(['sunny', 'people', 'albums', 'git-network', 'checkmark', 'close', 'refresh', 'sparkles'] as const).map((n) => <Icon key={n} name={n} size="lg" tone="primary" />)}</Row>
          <Row gap="md" wrap>{['whatsapp', 'linkedin', 'instagram', 'x', 'slack', 'telegram', 'imessage', 'sms'].map((n) => <NetworkIcon key={n} network={n} size="lg" />)}</Row>
        </Specimen>
        <Specimen name="GradientText" note="Words in a gradient, for the one line on a screen worth stopping on.">
          <GradientText variant="title" colors={[t.color.insightFrom, t.color.insightTo]}>Most close off the chat</GradientText>
        </Specimen>
        <Specimen name="SearchField" note="A search box at a control’s height.">
          <SearchField value={q} onChangeText={setQ} />
        </Specimen>
        <Specimen name="Tabs" note="Underline tabs switch between different content on one screen." bleed>
          <Tabs value={tab} onChange={setTab} items={[{ key: 'a', label: 'Promises' }, { key: 'b', label: 'Timeline' }]} />
        </Specimen>
        <Specimen name="SegmentedControl" note="Two to four views of the same thing.">
          <SegmentedControl label="Show" value={range} onChange={setRange} options={[{ value: 'today', label: 'Today' }, { value: 'week', label: 'This week' }]} />
        </Specimen>
        <Specimen name="Toggle, in a NavRow" note="On or off for a setting that takes effect at once." bleed>
          <SectionCard>
            <NavList rows={[{ label: 'Morning message', description: 'Today’s things on Telegram at 07:30', trailing: <Toggle label="Morning message" value={on} onChange={setOn} /> },
                            { label: 'Count LinkedIn', trailing: <Toggle label="Count LinkedIn" value={false} onChange={() => {}} disabled /> }]} />
          </SectionCard>
        </Specimen>
        <Specimen name="TextField" note="A label and a hint on the field’s outer edge, the typed words inset. An error replaces the hint.">
          <TextField label="Note" multiline maxLength={200} value={note} onChangeText={setNote} placeholder="Met at Kabir’s, works at Razorpay" hint="Only you see notes." />
          <TextField label="Name" value="" placeholder="Rohan Mehta" error="Add a name, or go back." />
        </Specimen>
        <Specimen name="QRCode" note="Pairing a phone. Dark on white in both themes, so every camera reads it.">
          <QRCode rows={SAMPLE_QR} size={160} label="Sample QR code" />
        </Specimen>
        <Specimen name="ActionMenu" note="What a long press on a card opens: the card lifted, its actions under it.">
          <Row><Button label="Open menu" onPress={() => setMenu(true)} /></Row>
          <ActionMenu open={menu} onClose={() => setMenu(false)} preview={<View style={{ marginHorizontal: -t.layout.gutter }}><PromiseCard item={SAMPLE} /></View>}
                      groups={[[{ label: 'Mark done', icon: 'checkmark', onPress: () => {} }, { label: 'Snooze a day', icon: 'time-outline', onPress: () => {} }, { label: 'Open chat', icon: 'chatbubble-outline', onPress: () => {} }],
                               [{ label: 'Not needed', icon: 'close', onPress: () => {} }]]} />
        </Specimen>
        <Specimen name="Surface: card · outline · raised · dashed" note="Anything that sits on the page as an object. Only cards cast a shadow.">
          <Surface><Text>Card</Text></Surface><Surface variant="outline"><Text>Outline</Text></Surface><Surface variant="raised"><Text>Raised</Text></Surface><Surface variant="dashed"><Text>Dashed</Text></Surface>
        </Specimen>
        <Specimen name="Divider" note="A hairline between sections that are actually different.">
          <Divider />
        </Specimen>
        <Specimen name="Skeleton · CardSkeleton · RowSkeleton" note="Placeholders at the size of what’s coming, so nothing jumps when it loads." bleed>
          <View style={{ paddingHorizontal: t.layout.gutter, gap: t.space.sm }}><Skeleton width="70%" /><Skeleton width="45%" /></View>
          <CardSkeleton />
          <RowSkeleton />
        </Specimen>
        <Specimen name="SectionLabel" note="The small spaced label over a group of rows." bleed>
          <SectionLabel trailing={<Text variant="caption" tone="tertiary">3</Text>}>Closest first</SectionLabel>
        </Specimen>
        <Specimen name="ListRow" note="Lead, title, subtitle and a trailing time. Every list is made of these." bleed>
          <ListRow lead={<Avatar name="Ma" />} title="Ma" subtitle="Book Ma’s train ticket" trailing={<Text variant="caption" tone="tertiary">2d</Text>} onPress={() => {}} />
        </Specimen>
        <Specimen name="SwipeRow" note="Swipe left for Done, right for Not needed. The icon pops with one tick where letting go commits." bleed>
          <SwipeRow trailing={{ label: 'Done', icon: 'checkmark', tone: 'success', onAction: () => {} }} leading={{ label: 'Not needed', icon: 'close', tone: 'neutralAction', onAction: () => {} }}>
            <ListRow lead={<Avatar name="Kabir Anand" />} title="Kabir Anand" subtitle="Return Kabir’s tripod" />
          </SwipeRow>
        </Specimen>
        <Specimen name="EmptyState" note="What isn’t here, then what happens next." bleed>
          <EmptyState title="Nothing you said you’d do needs you today." body="Older things are assumed done, unless someone chases you about them." />
        </Specimen>
        <Specimen name="SplitBar" note="A whole split into up to three parts, in the order you read them.">
          <SplitBar parts={[{ label: 'Done', value: 5, color: 'series1' }, { label: 'Settled', value: 1, color: 'series2' }, { label: 'Quiet', value: 2, color: 'series3' }]} />
        </Specimen>
        <Specimen name="SourceTooltip" note="The words a promise came from, grown from where you touched. Any touch outside closes it.">
          <Press accessibilityRole="button" accessibilityLabel="Show the source" onPress={(e) => setTip({ x: e.nativeEvent.pageX, y: e.nativeEvent.pageY })}
                 style={{ alignSelf: 'flex-start' }}>
            <Text variant="sentenceSmall" style={{ textDecorationLine: 'underline', textDecorationColor: t.color.accent }}>send the rent agreement scan</Text>
          </Press>
          <SourceTooltip quote={SAMPLE.source_text} at={tip} caption="Rohan, 2d ago" onClose={() => setTip(null)} />
        </Specimen>
      </Section>
      <Section title="Feedback" note="Banner: a state worth knowing before reading the screen. Toast: what happened a moment ago. Sheet: a secondary choice. Dialog: a decision that’s hard to undo. ReasonSheet: why, asked after the action, skippable.">
        <Specimen name="Banner: warning · info · success · danger" note="A state, then its impact.">
          <Banner tone="warning" title="WhatsApp isn’t syncing" body="Last message arrived 13 hours ago. New promises won’t show up until your Mac syncs again." action={{ label: 'Open sources', onPress: () => {} }} />
          <Banner tone="info" title="Telegram not paired" body="Pair it to get today’s promises every morning at 07:30." />
          <Banner tone="success" title="LinkedIn imported" body="312 messages read and 4 promises found." />
          <Banner tone="danger" title="Import failed" body="Couldn’t read this file. Export it again as JSON, then try once more." />
        </Specimen>
        <Specimen name="Toast · useToast" note="Object and state, over the tab bar. With Undo it stays 5 s, without 3 s. ToastProvider sits at the app’s root.">
          <Row gap="sm" wrap>
            <Button label="Show toast" onPress={() => toast.show('Chat muted')} />
            <Button label="Show with Undo" onPress={() => toast.show('Marked done', () => {})} />
          </Row>
        </Specimen>
        <Specimen name="BottomSheet · ConfirmDialog · ReasonSheet" note="Each opens over the screen. A drag down or a tap outside closes a sheet.">
          <Row gap="sm" wrap>
            <Button label="Open sheet" onPress={() => setSheet(true)} />
            <Button label="Open dialog" onPress={() => setDialog(true)} />
            <Button label="Ask why" onPress={() => setWhy(true)} />
          </Row>
        </Specimen>
        <ReasonSheet open={why} title="Why isn’t it needed?" subtitle="Return Kabir’s tripod" reasons={REASONS}
                     onPick={() => setWhy(false)} onSkip={() => setWhy(false)} />
        <BottomSheet open={sheet} onClose={() => setSheet(false)} title="Snooze until" subtitle="It leaves Today and comes back then."
                     footer={<Button label="Snooze 3 days" variant="primary" onPress={() => setSheet(false)} />}>
          <NavList rows={[{ label: 'Tomorrow morning', onPress: () => setSheet(false) }, { label: 'This weekend', onPress: () => setSheet(false) }, { label: 'Next week', onPress: () => setSheet(false) }]} />
        </BottomSheet>
        <ConfirmDialog open={dialog} destructive title="Unlink WhatsApp?" body="soloyolo stops reading your chats. Promises already found stay on your list."
                       confirmLabel="Unlink WhatsApp" onCancel={() => setDialog(false)} onConfirm={() => setDialog(false)} />
      </Section>
      <Section title="Status and choices" note="StatusBadge is the only place a state gets its word and colour. ChipGroup filters a list; OptionList is a choice that needs explaining, with soloyolo’s pick marked. ReviewStrip asks you to confirm what a signal suggests.">
        <Specimen name="StatusBadge" note="Every state a promise can be in, from STATUS.">
          <Row gap="md" wrap>{(Object.keys(STATUS) as Status[]).map((k) => <StatusBadge key={k} status={k} />)}</Row>
        </Specimen>
        <Specimen name="ChipGroup" note="Filters a list. One line that slides sideways." bleed>
          <ChipGroup scroll label="Show" value={chip} onChange={setChip}
                     options={[{ value: 'all', label: 'All', count: 9 }, { value: 'me', label: 'You owe', count: 6 }, { value: 'them', label: 'Owed to you', count: 3 }, { value: 'money', label: 'Money', count: 1 }]} />
        </Specimen>
        <Specimen name="OptionList" note="A choice that needs a line of explanation.">
          <OptionList label="Snooze until" value={opt} onChange={setOpt} options={[
            { value: '1', label: 'Tomorrow', description: 'Back on Today first thing.', trailing: 'Tue, Nov 10' },
            { value: '3', label: 'In 3 days', trailing: 'Thu, Nov 12', suggested: 'The nudge looks again after three quiet days.' },
            { value: '7', label: 'Next week', description: 'Back the same day next week.', trailing: 'Mon, Nov 16' },
          ]} />
        </Specimen>
        <Specimen name="ReviewStrip" note="soloyolo suggests, you decide: a signal says it’s settled, one action closes it.">
          <ReviewStrip message="Bank SMS: ₹14,500 sent to landlord@ybl on Nov 4" actionLabel="Mark done" onAction={() => {}} />
        </Specimen>
        <Specimen name="StatTile · StatRow" note="Numbers side by side, three at most." bleed>
          <StatRow>
            <StatTile label="You owe" value="2" tone="accent" />
            <StatTile label="Rohan owes" value="0" />
            <StatTile label="Closed" value="5" tone="success" hint="this month" />
          </StatRow>
        </Specimen>
        <Specimen name="InlineError" note="A section that failed to load. The rest of the screen keeps working." bleed>
          <InlineError title="Couldn’t load your promises." body="soloyolo on your Mac didn’t answer. Check it’s running, then try again." onRetry={() => {}} />
        </Specimen>
        <Specimen name="NavRow with lead, description, trailing" note="A row that goes somewhere." bleed>
          <SectionCard>
            <NavList rows={[
              { lead: <NetworkIcon network="whatsapp" size="md" />, label: 'WhatsApp', description: '+91 98xxx xx41', trailing: <StatusBadge status="today" />, onPress: () => {} },
              { lead: <Avatar name="Priya Nair" size="sm" />, label: 'Priya Nair', description: 'Design Lead, Northwind Labs', onPress: () => {} },
            ]} />
          </SectionCard>
        </Specimen>
      </Section>
      <Section title="Layout" note="SectionCard groups rows on the paper; KeyValueList and NavList are what goes inside. StepHeader for short setups.">
        <Specimen name="SectionCard · KeyValueList" note="A titled group, label and value on each row." bleed>
          <SectionCard title="WhatsApp" action={{ label: 'Unlink', onPress: () => {} }}>
            <KeyValueList items={[{ label: 'Messages', value: '5,602' }, { label: 'Last sync', value: '4 min ago', tone: 'success' }, { label: 'Group chats', value: 'Read as evidence' }]} />
          </SectionCard>
        </Specimen>
        <Specimen name="SectionCard · NavList" note="Rows that each open something, with a value and a chevron." bleed>
          <SectionCard title="Settings">
            <NavList rows={[{ icon: 'time-outline', label: 'Morning message', value: '07:30', onPress: () => {} }, { icon: 'link-outline', label: 'Linked sources', value: '2', onPress: () => {} }, { icon: 'settings-outline', label: 'Privacy log', onPress: () => {} }]} />
          </SectionCard>
        </Specimen>
        <Specimen name="StepHeader" note="Where you are in a short setup.">
          <StepHeader step={2} total={3} label="Pair Telegram" />
        </Specimen>
      </Section>
      <Section title="Motion" note="Quick and calm. Under 400 ms, no bounce on layout, off when the phone asks for reduced motion.">
        <View style={{ paddingHorizontal: t.layout.gutter, alignItems: 'flex-start' }}>
          <Button label="Replay" size="sm" icon="refresh" onPress={() => setReplay((x) => x + 1)} />
        </View>
        <Specimen name="RollingNumber" note="A count that changes rolls only the digits that changed. It shows the number at once when a screen opens.">
          <RollingNumber value={read} format={formatCount} after=" messages read" variant="heading" />
          <Row gap="sm"><Button label="Add 1" size="sm" icon="add" onPress={() => setRead((n) => n + 1)} /><Button label="Add 100" size="sm" onPress={() => setRead((n) => n + 100)} /><Button label="Take 1" size="sm" onPress={() => setRead((n) => n - 1)} /></Row>
        </Specimen>
        <Specimen name="CountUp · Loader" note="CountUp counts from zero, for a first reveal. Loader’s dots hop while a screen waits.">
          <Row gap="lg"><CountUp key={replay} value={5602} format={(n) => n.toLocaleString('en-IN')} variant="display" /><Loader label="Reading your chats" /></Row>
        </Specimen>
        <Specimen name="FadeIn · Stagger · riseIn" note="Things rise into place, never from nothing. A list lands one row after another.">
          <View key={`s${replay}`}><Stagger>{['Rohan Mehta', 'Ma', 'Priya Nair'].map((n) => <Row key={n} gap="sm" padY="xs"><Avatar name={n} size="sm" /><Text>{n}</Text></Row>)}</Stagger></View>
          <FadeIn key={`f${replay}`}><Text variant="small" tone="secondary">Rose into place on open.</Text></FadeIn>
        </Specimen>
        <Specimen name="ease" note="The token curves, each over 400 ms. Out for entrances, exit for leaving, focus for a change in place.">
          {(Object.keys(ease) as (keyof typeof ease)[]).map((k) => <CurveTrack key={k} name={k} run={replay} />)}
        </Specimen>
        <Specimen name="haptic" note="One buzz per gesture, when it means something. Silent on the web.">
          <Row gap="sm" wrap>
            <Button label="Tick" size="sm" onPress={haptic.tick} /><Button label="Hold" size="sm" onPress={haptic.hold} />
            <Button label="Success" size="sm" onPress={haptic.success} /><Button label="Error" size="sm" onPress={haptic.error} />
          </Row>
        </Specimen>
        <Stack gap="lg">
          <TokenList title="motion · durations" tokens={t.motion} unit=" ms" />
          <TokenRows title="curve" tokens={t.curve} />
          <TokenRows title="spring" tokens={t.spring} />
          <TokenList title="scale" tokens={t.scale} />
          <TokenList title="gesture" tokens={t.gesture} />
        </Stack>
      </Section>
      <Section title="Format" note="One way to write numbers and time. Screens never format by hand.">
        <SectionCard>
          <KeyValueList items={[{ label: 'formatINR(14500)', value: formatINR(14500) }, { label: 'formatCount(5602)', value: formatCount(5602) },
                                { label: 'formatCompact(15400)', value: formatCompact(15400) }, { label: 'plural(3, chat)', value: plural(3, 'chat') },
                                { label: 'formatRelative(4 min)', value: formatRelative(now - 240) }, { label: 'formatRelative(3 days)', value: formatRelative(now - 3 * 86400) },
                                { label: 'formatDate(2025)', value: formatDate(1744329600) }]} />
        </SectionCard>
      </Section>
      <Section title="Patterns" note="Whole screens: Screen for a full screen, StatusScreen for a result. Shown here in frames; in the app they fill the screen.">
        <Specimen name="Screen: Header, Body, Footer" note="A full screen with a back button, a scrolling body and one primary action.">
          <Frame height={360}>
            <Screen>
              <Screen.Header title="Mute Ma" subtitle="Messages in this chat stop being read for promises." onBack={() => {}} />
              <Screen.Body>
                <SectionCard><KeyValueList items={[{ label: 'Messages', value: '1,204' }, { label: 'Open promises', value: '2' }]} /></SectionCard>
              </Screen.Body>
              <Screen.Footer><Button label="Mute chat" variant="primary" /></Screen.Footer>
            </Screen>
          </Frame>
        </Specimen>
        <Specimen name="StatusScreen: success · error · pending · info" note="A result that fills the screen, with at most one action.">
          {(['success', 'error', 'pending', 'info'] as const).map((tone) => (
            <Frame key={tone} height={360}>
              <StatusScreen tone={tone} title={{ success: 'Chats imported', error: 'Import failed', pending: 'Reading your chats', info: 'Telegram not paired' }[tone]}
                            body={{ success: '312 messages read and 4 promises found.', error: 'Couldn’t read this file. Export it again as JSON.', pending: 'This takes a minute or two.', info: 'Pair it to get today’s promises every morning at 07:30.' }[tone]}
                            primary={tone === 'pending' ? undefined : { label: { success: 'Go to Today', error: 'Try again', info: 'Pair Telegram' }[tone], onPress: () => {} }} />
            </Frame>
          ))}
        </Specimen>
        <Specimen name="Wash · TopBar · useScrollChrome" note="Every screen starts with the wash and ends with the bar. Scroll the frame: the bar fills in and takes the title.">
          <ChromeDemo />
        </Specimen>
        <Specimen name="FloatingTabBar" note="The app’s tab bar, a floating dock with a sliding pill.">
          <Frame height={t.layout.tabBarClearance}>
            <FloatingTabBar items={TABS} active={dock} onSelect={setDock} />
          </Frame>
        </Specimen>
        <Specimen name="DotGrid" note="The dotted paper behind Today’s header, fading out. Nowhere else.">
          <Frame height={t.size.statusMark}><DotGrid height={t.size.statusMark} /></Frame>
        </Specimen>
      </Section>
      <Section title="Blocks" note="Whole patterns, imported as they are. Screens are made of these.">
        <Specimen name="TodayHeader" note="The date, the greeting and how many things matter today." bleed><TodayHeader count={3} /></Specimen>
        <Specimen name="PromiseSentence" note="Who owes what, as a sentence, the owed words underlined. Tap them here to see where they came from.">
          <PromiseSentence item={SAMPLE} showSource />
          <PromiseSentence item={WAITING} size="small" />
          <PromiseSentence item={QUIET} size="small" struck />
        </Specimen>
        <Specimen name="PromiseParts" note="A promise taken apart: what, by when, for whom.">
          <Surface><PromiseParts item={SAMPLE} /></Surface>
        </Specimen>
        <Specimen name="Quote" note="What they wrote, under a promise. Tap opens the chat at that message.">
          <Quote text={SAMPLE.source_text} onPress={() => {}} />
        </Specimen>
        <Specimen name="PromiseCard" note="Today’s card. Swipe left for Done, right for Not needed." bleed>
          <View style={{ gap: t.layout.cardGap }}>
            <PromiseCard item={SAMPLE} onDone={() => {}} onDismiss={() => {}} /><PromiseCard item={WAITING} onDone={() => {}} onDismiss={() => {}} />
          </View>
        </Specimen>
        <Specimen name="CheckInCard" note="One quiet promise, asked about plainly. More waiting stack behind it." bleed>
          <CheckInCard item={QUIET} waiting={2} yes={{ label: 'Still on', onPress: () => {} }} no={{ label: 'It’s done', onPress: () => {} }} onSkip={() => {}} />
        </Specimen>
        <Specimen name="InsightCard" note="Something soloyolo noticed, said once. One on a screen at most." bleed>
          <InsightCard eyebrow="The last 30 days" label="What closes your promises" headline="Most close off the chat"
                       body="4 of the 6 you gave a reason for were done somewhere soloyolo can’t read. That’s why quiet ones count as done." />
        </Specimen>
        <Specimen name="PromiseRow · PersonRow" note="A promise or a person in a list." bleed>
          <View><PromiseRow item={SAMPLE} state="today" /><PromiseRow item={WAITING} state="quiet" showPerson={false} /><PersonRow name="Ma" networks={['whatsapp']} youOwe={2} last={now - 2400} /></View>
        </Specimen>
        <Specimen name="QuietPile" note="Quiet things, assumed done, folded into one pile." bleed><QuietPile names={['Kabir Anand', 'Arjun Sethi', 'Meera Iyer', 'Tanvi Rao', 'Ma']} /></Specimen>
        <Specimen name="PersonHeader · TimelineEvent" note="The top of a person’s screen, then the messages a promise came from." bleed>
          <PersonHeader name="Rohan Mehta" network="whatsapp" subtitle="Last talked 3h ago" actions={[{ label: 'Open chat', onPress: () => {} }, { label: 'Mute', onPress: () => {} }]} />
          <View>
            <TimelineEvent who="Rohan" text="Agreement ka scan bhej dena kal tak" ts={now - 2 * 86400} fromMe={false} isSource />
            <TimelineEvent who="Rohan" text="haan bhejta hoon" ts={now - 2 * 86400 + 600} fromMe last />
          </View>
        </Specimen>
        <Specimen name="NudgeSheet" note="A few ready messages for one promise. soloyolo never sends; the words open in your own app.">
          <Row><Button label="Draft a message" icon="paper-plane-outline" onPress={() => setNudge(true)} /></Row>
          <NudgeSheet open={nudge} item={SAMPLE} whatsapp onWhatsApp={() => setNudge(false)} onShare={() => setNudge(false)} onClose={() => setNudge(false)} />
        </Specimen>
        <Specimen name="KeywordField" note="A few words kept as chips. Tap a kept word to take it off.">
          <KeywordField label="Still catch these words" words={words} onChange={setWords} suggestions={['₹', 'rent', 'pay']} placeholder="A word, then return" />
        </Specimen>
        <Specimen name="SourceRow" note="A place soloyolo reads from, and its state." bleed>
          <SectionCard><SourceRow icon="logo-whatsapp" name="WhatsApp" state="synced 4m ago" tone="on" note="5,602 messages" /><SourceRow icon="logo-slack" name="Slack" state="on hold" tone="hold" note="Waiting on your employer" last /></SectionCard>
        </Specimen>
        <Specimen name="OnboardingStep: done · now · later" note="First run, one step open at a time." bleed>
          <View style={{ gap: t.layout.cardGap }}>
            <OnboardingStep n={1} icon="logo-whatsapp" title="Link WhatsApp" state="done" body="" doneNote="5,602 messages read" />
            <OnboardingStep n={2} icon="paper-plane-outline" title="Pair Telegram" state="now" how="python -m spike telegram pair" action={{ label: 'Check again', onPress: () => {} }}
                            body="Each morning at 07:30 you get the one to three things that matter today." />
            <OnboardingStep n={3} icon="cloud-upload-outline" title="Import your other chats" state="later" body="LinkedIn, Instagram and X come from their data exports." />
          </View>
        </Specimen>
        <Specimen name="PairingCode" note="A code to read across to another app, with the steps to get there.">
          <PairingCode code="4F7K2Q9X" steps={['On your phone, open WhatsApp, then Linked devices.', 'Tap Link a device, then Link with phone number instead.', 'Type this code. It works for a few minutes.']} />
        </Specimen>
        <Specimen name="ImportProgress" note="An import showing what it has found so far." bleed>
          <ImportProgress network="linkedin" headline="Found 2 promises so far" detail="780 messages from 64 people" progress={0.6} skipped="46 messages skipped. Sponsored messages and group threads aren’t read."
                          stages={[{ label: 'Reading messages', state: 'done', value: '780' }, { label: 'Matching people', state: 'done', value: '64' }, { label: 'Finding promises', state: 'now', value: '2' }]} />
        </Specimen>
        <Specimen name="ReadTicks" note="A read pass ticking off each chat, with what it found.">
          <ReadTicks ticks={TICKS} />
        </Specimen>
        <Specimen name="MergeSuggestion" note="Two people who may be one, with why." bleed>
          <MergeSuggestion a={{ name: 'Priya Nair', networks: ['linkedin', 'whatsapp'], detail: 'Northwind Labs', messages: 312 }} b={{ name: 'Priya N', networks: ['instagram'], detail: 'Northwind Labs', messages: 14 }}
                           reasons={['Same first name and initial', 'Both linked to Northwind Labs']} onSame={() => {}} onDifferent={() => {}} />
        </Specimen>
        <Specimen name="EdgeRow" note="How two people you know are connected." bleed>
          <SectionCard>
            <EdgeRow first from="Priya Nair" to="Arjun Sethi" kind="referred" note="forwarding your profile to Arjun at Quill" quote="Sent your profile to Arjun too, he runs Quill and is hiring designers" ts={now - 3 * 86400} />
            <EdgeRow from="Kabir Anand" to="Meera Iyer" kind="knows" note="treks with Meera" />
          </SectionCard>
        </Specimen>
        <Specimen name="WeekReview" note="The week in one card: what closed and how." bleed><WeekReview range="Nov 3 to Nov 10" done={5} settled={1} quiet={2} /></Specimen>
      </Section>
    </View>
  )
}

// a real code for a sample link (spike/qr.py made it), so the specimen scans
const SAMPLE_QR = [
  '1111111001010001001011111100101111111',
  '1000001000001011101101100111101000001',
  '1011101011110001000111111010101011101',
  '1011101010000100011110001110101011101',
  '1011101011101101000101111010001011101',
  '1000001011000101101001101011001000001',
  '1111111010101010101010101010101111111',
  '0000000011010000000111001000000000000',
  '1011111001011100001010000111001111100',
  '0110010111010101100001111000110000100',
  '1111011111101110001010001011100101111',
  '1000110001111100101001111010000001010',
  '0000111011111000111001100111101110110',
  '1011110111011110010011010010100000100',
  '1111111000100011010001101011100111001',
  '1010100111111100111101100011001110000',
  '0100111110011110100001000100001001101',
  '0010010010100001001011011010110101000',
  '1100101111101101101101001101010110011',
  '1101000100101011001111100000110001010',
  '0111111011100111011110000111001010101',
  '0101000000100000001100010100100100110',
  '1111101111111101101010101011111000101',
  '0000100011000011000010000011010110001',
  '0110011001010001001011101011001110101',
  '1011110101101001110001000100010001010',
  '1011101100111100010011100011110101011',
  '1010010110110000101001111001110101011',
  '1001111111000110111000000101111110111',
  '0000000011011010010101110011100011110',
  '1111111001101111010001001000101010001',
  '1000001011000001011111101010100010011',
  '1011101010100101100001011011111111101',
  '1011101010111101001011100101011011001',
  '1011101011000001101100001011010100111',
  '1000001000111111000111011010111111001',
  '1111111010010111111101101111000111111',
]

export default function DesignScreen() {
  const outer = useTheme()
  const router = useRouter()
  const [scheme, setScheme] = useState<Scheme>(outer.scheme)
  return (
    <ThemeProvider scheme={scheme}>
      <Themed scheme={scheme} setScheme={setScheme} close={() => (router.canGoBack() ? router.back() : router.replace('/'))} />
    </ThemeProvider>
  )
}

/** The catalog in the theme it pins: a screen like any other, with the wash, a scroller and the TopBar holding Close. */
function Themed({ scheme, setScheme, close }: { scheme: Scheme; setScheme: (s: Scheme) => void; close: () => void }) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const chrome = useScrollChrome()
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
      <Animated.ScrollView showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16}
                           contentContainerStyle={{ paddingTop: insets.top + t.size.topBar, paddingBottom: insets.bottom + t.space.huge, gap: t.layout.sectionGap }}>
        <Wash />
        <View style={{ gap: t.space.md }}>
          <PageTitle title="Design system" subtitle="@soloyolo/design-system: tokens, components and blocks. Everything on every screen comes from here." />
          <Tabs value={scheme} onChange={setScheme} items={[{ key: 'light', label: 'Light' }, { key: 'dark', label: 'Dark' }]} />
        </View>
        <Catalog />
      </Animated.ScrollView>
      <TopBar y={chrome.y} title="Design system" leading={<IconButton icon="chevron-down" label="Close" onPress={close} />} />
    </View>
  )
}
