import { ActionMenu, type MenuAnchor, Banner, CardSkeleton, CheckInCard, Chip, InsightCard, EmptyState, Icon, InlineError, PromiseCard, TopBar, Wash, useScrollChrome, QuietPile, Row, SectionLabel, Text, TodayHeader, formatRelative, plural, useTheme } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useState } from 'react'
import { RefreshControl, View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { refresh, useData, useMode } from '../../lib/api'
import { failBody } from '../../lib/errors'
import { sayInsight } from '../../lib/insight'
import { useGapMotion, useMarks } from '../../lib/marks'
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
  // "It's done" crosses the promise off on its card (CheckInCard `crossed`), then the next one steps up. The card
  // being crossed off stays in front while its line is drawn: once marked done it is no longer quiet, so the list
  // drops it as soon as the data refreshes, and the deck would skip ahead mid-stroke.
  const [crossing, setCrossing] = useState<Item | null>(null)
  const front = crossing ?? deck[0]
  const crossOff = (it: Item) => {
    if (crossing) return
    setCrossing(it)
    void marks.done(it)
  }
  const crossed = (it: Item) => { next(it); setCrossing(null) }
  // "Still on" makes a quiet promise live, so it joins Today's list above the deck. Shown there at once, it pushed the
  // deck a card's height down mid-tap and the next tap landed on another card. It joins once the deck is through.
  const [kept, setKept] = useState<string[]>([])
  const today = (s.data?.today ?? []).filter((x) => !(deck.length && kept.includes(keyOf(x))))
  const [menu, setMenu] = useState<{ item: Item; at?: MenuAnchor } | null>(null) // the card a long-press lifted, and where it is
  const n = s.data?.today.length ?? 0
  // Today emptied by your own hand, while you watched: the one moment it celebrates. Opening the app to an empty
  // Today is calm, not a celebration, because nothing was done to earn it.
  const [hadSome, setHadSome] = useState(false)
  if (n && !hadSome) setHadSome(true)
  const cleared = !!s.data && !n && hadSome
  const open = (it: Item) => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.source_message_id) } })
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.ScrollView showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: insets.top, paddingBottom: t.layout.tabBarClearance }}
                refreshControl={<RefreshControl refreshing={false} onRefresh={refresh} />}>
      <Wash />
      <TodayHeader count={s.data ? n : null} failed={!!s.error && !s.data} cleared={cleared} />
      {mode === 'demo' && (
        <Row padX="xl" gap="xs" style={{ marginBottom: t.space.lg }}>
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
      {s.error ? <InlineError title="We couldn’t load today’s list." body={failBody(preview ? 'live' : mode)} onRetry={refresh} /> : null}
      {s.loading && !s.data && !s.error ? <><CardSkeleton /><CardSkeleton /><CardSkeleton /></> : null}
      {today.map((it) => (
        <Animated.View key={keyOf(it)} {...gap}>
          <PromiseCard item={it} onPress={() => open(it)} onDone={() => marks.done(it)} onDismiss={() => marks.dismiss(it)} onSettle={() => marks.done(it)} onLongPress={(at) => setMenu({ item: it, at })} />
        </Animated.View>
      ))}
      <Animated.View layout={gap.layout}>
      {s.data && !n ? (
        cleared
          ? <EmptyState title="Today is clear." body="Everything that needed you is done or let go. New promises show up here as your chats come in." />
          : <EmptyState title="Nothing you said you’d do needs you today." body="Older things are assumed done, unless someone chases you about them." />
      ) : null}
      {n ? <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.space.xl }}>Swipe left when it’s done, right if it’s not needed. Hold a card for more.</Text> : null}
      {front && s.data ? (
        <>
          <SectionLabel>{`Still on? · ${crossing && !deck.some((x) => keyOf(x) === keyOf(crossing)) ? deck.length + 1 : deck.length}`}</SectionLabel>
          <CheckInCard item={front} waiting={deck.filter((x) => keyOf(x) !== keyOf(front)).length} onSkip={() => next(front)}
                       crossed={!!crossing} onCrossed={() => crossed(front)}
                       yes={{ label: 'Still on', onPress: () => { setKept((k) => [...k, keyOf(front)]); void marks.keep(front); next(front) } }}
                       no={{ label: 'It’s done', onPress: () => crossOff(front) }} />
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
                  [{ label: 'Mark done', icon: 'checkmark', onPress: () => marks.done(menu.item) },
                   { label: 'Snooze a day', icon: 'time-outline', onPress: () => marks.snooze(menu.item, 1) },
                   { label: 'Open chat', icon: 'chatbubble-outline', onPress: () => open(menu.item) }],
                  [{ label: 'Not needed', icon: 'close', onPress: () => marks.dismiss(menu.item) }],
                ] : []} />
    </View>
  )
}
