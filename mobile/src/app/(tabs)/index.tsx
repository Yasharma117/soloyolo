import { ActionMenu, type FlyFrom, type MenuAnchor, Banner, CardSkeleton, CheckInCard, Chip, InsightCard, EmptyState, Icon, InlineError, PromiseCard, TopBar, Wash, useScrollChrome, QuietPile, Row, SectionLabel, Text, TodayHeader, formatRelative, plural, useTheme } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useState } from 'react'
import { RefreshControl, View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { refresh, useData, useMode } from '../../lib/api'
import { failBody } from '../../lib/errors'
import { sayInsight } from '../../lib/insight'
import { useGapMotion, useMarks } from '../../lib/marks'
import { Nudge } from '../../lib/nudge'
import { keyOf, type Insight, type Item, type SetupStatus, type Status, type TodaySummary } from '../../lib/types'

export default function Today() {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const router = useRouter()
  const mode = useMode()
  const marks = useMarks()
  const gap = useGapMotion() // a card that leaves lets the ones under it slide up
  const chrome = useScrollChrome()
  // ?state=empty|error|loading shows that state on demand, for review (listed in /screens)
  const { state: preview } = useLocalSearchParams<{ state?: 'empty' | 'error' | 'loading' }>()
  const live = useData<TodaySummary>('/api/today')
  const s = preview === 'loading' ? { data: null, error: null, loading: true }
    : preview === 'error' ? { data: null, error: 'preview', loading: false }
    : preview === 'empty' ? { data: { today: [], live: 0, quiet: 0, open: 0 }, error: null, loading: false } : live
  const all = useData<Item[]>('/api/all')
  const status = useData<Status>('/api/status')
  const setup = useData<SetupStatus>('/api/setup')
  const insight = sayInsight(useData<Insight>('/api/insight').data)
  const wa = status.data?.networks.find((x) => x.network === 'whatsapp')
  const [openedAt] = useState(() => Date.now() / 1000) // the clock is read once, when Today opens
  const stale = wa && openedAt - wa.last > 12 * 3600
  const unread = preview ? 0 : setup.data?.unread ?? 0 // chats no pass has read: promises in them aren't here yet
  const quiet = (all.data ?? []).filter((x) => !x.live)
  // the Still on? deck: quiet ones asked about one at a time; Skip just moves on (it stays quiet, so assumed done)
  const [seen, setSeen] = useState<string[]>([])
  const deck = quiet.filter((x) => !x.suggestion && !seen.includes(keyOf(x)))
  const next = (it: Item) => setSeen((s) => [...s, keyOf(it)])
  // "Still on" makes a quiet promise live, so it joins Today's list above the deck. Shown there at once, it pushed the
  // deck a card's height down mid-tap and the next tap landed on another card. It joins once the deck is through.
  const [kept, setKept] = useState<string[]>([])
  const today = (s.data?.today ?? []).filter((x) => !(deck.length && kept.includes(keyOf(x))))
  const [menu, setMenu] = useState<{ item: Item; at?: MenuAnchor; from?: FlyFrom } | null>(null) // the card a long-press lifted, where it is, and its avatar
  const [nudge, setNudge] = useState<Item | null>(null) // the promise a message is being drafted for
  const n = s.data?.today.length ?? 0
  const open = (it: Item) => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.source_message_id) } })
  // the quote is that message in their chat (an item's source is always in its person's thread), so it opens the Timeline there
  const jump = (it: Item) => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.source_message_id), at: String(it.source_message_id) } })
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.ScrollView showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: insets.top, paddingBottom: t.layout.tabBarClearance }}
                refreshControl={<RefreshControl refreshing={false} onRefresh={refresh} />}>
      <Wash />
      <TodayHeader count={s.data ? n : null} failed={!!s.error && !s.data} />
      {mode === 'demo' && (
        <Row gap="xs" style={{ paddingHorizontal: t.layout.gutter, marginBottom: t.space.lg }}>
          <Icon name="flask-outline" size="xs" tone="secondary" /><Chip label="Demo: made-up people" />
        </Row>
      )}
      {stale ? (
        <View style={{ paddingHorizontal: t.layout.gutter, marginBottom: t.space.lg }}>
          <Banner tone="warning" title="WhatsApp isn’t syncing"
                  body={`Last message arrived ${formatRelative(wa!.last)}. New promises won’t show up until your Mac syncs again.`}
                  action={{ label: 'Open sources', onPress: () => router.navigate('/sources') }} />
        </View>
      ) : null}
      {unread && mode === 'live' ? (
        <View style={{ paddingHorizontal: t.layout.gutter, marginBottom: t.space.lg }}>
          <Banner title={`${plural(unread, 'chat hasn’t', 'chats haven’t')} been read yet`} body="Promises in them won’t show up here until soloyolo reads them."
                  action={{ label: 'Read them', onPress: () => router.push('/welcome') }} />
        </View>
      ) : null}
      {s.error ? <InlineError title="Couldn’t load today’s list." body={failBody(preview ? 'live' : mode)} onRetry={refresh} /> : null}
      {s.loading && !s.data && !s.error ? <><CardSkeleton /><CardSkeleton /><CardSkeleton /></> : null}
      {today.map((it) => (
        <Animated.View key={keyOf(it)} {...gap}>
          <PromiseCard item={it} onPress={() => open(it)} onDone={(from) => marks.done(it, from)} onDismiss={() => marks.dismiss(it)} onSettle={(from) => marks.done(it, from)} onLongPress={(at, from) => setMenu({ item: it, at, from })} onQuotePress={() => jump(it)} />
        </Animated.View>
      ))}
      <Animated.View layout={gap.layout}>
      {s.data && !n ? (
        <EmptyState title="Nothing you said you’d do needs you today." body="Older things are assumed done, unless someone chases you about them." />
      ) : null}
      {n ? <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter }}>Swipe left when it’s done, right if it’s not needed. Hold a card for more.</Text> : null}
      {deck.length && s.data ? (
        <>
          <SectionLabel>{`Still on? · ${deck.length}`}</SectionLabel>
          <CheckInCard item={deck[0]!} waiting={deck.length - 1} onSkip={() => next(deck[0]!)}
                       yes={{ label: 'Still on', onPress: () => { const it = deck[0]!; setKept((k) => [...k, keyOf(it)]); void marks.keep(it); next(it) } }}
                       no={{ label: 'It’s done', onPress: () => { void marks.done(deck[0]!); next(deck[0]!) } }} />
        </>
      ) : null}
      {insight && s.data ? <View style={{ marginTop: t.layout.sectionGap }}><InsightCard {...insight} /></View> : null}
      {quiet.length && s.data ? (
        <>
          <SectionLabel>Quiet · assumed done</SectionLabel>
          <QuietPile names={quiet.map((q) => q.name)} onPress={() => router.navigate('/all')} />
        </>
      ) : null}
      </Animated.View>
    </Animated.ScrollView>
    <TopBar y={chrome.y} title="Today" at={150} />
    {/* the held card is lifted where it is: with `anchor` the copy is drawn full width over the original */}
    <ActionMenu open={!!menu} onClose={() => setMenu(null)} anchor={menu?.at} aboveTabBar
                preview={menu ? (menu.at ? <PromiseCard item={menu.item} /> : <View style={{ marginHorizontal: -t.layout.gutter }}><PromiseCard item={menu.item} /></View>) : null}
                groups={menu ? [
                  [{ label: 'Mark done', icon: 'checkmark', onPress: () => marks.done(menu.item, menu.from) },
                   { label: 'Open chat', icon: 'chatbubble-outline', onPress: () => open(menu.item) },
                   // the menu's layer goes first; a sheet opened in the same frame can fail to show on iOS
                   { label: 'Draft a message', icon: 'paper-plane-outline', onPress: () => { const it = menu.item; setTimeout(() => setNudge(it), t.motion.base) } }],
                  // the same lengths as the snooze sheet on a person's page
                  [{ label: 'Snooze a day', icon: 'time-outline', onPress: () => marks.snooze(menu.item, 1) },
                   { label: 'Snooze 3 days', icon: 'time-outline', onPress: () => marks.snooze(menu.item, 3) },
                   { label: 'Snooze a week', icon: 'time-outline', onPress: () => marks.snooze(menu.item, 7) },
                   { label: 'Snooze a month', icon: 'time-outline', onPress: () => marks.snooze(menu.item, 30) }],
                  [{ label: 'Not needed', icon: 'close', onPress: () => marks.dismiss(menu.item) }],
                ] : []} />
    <Nudge item={nudge} onClose={() => setNudge(null)} />
    </View>
  )
}
