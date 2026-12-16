import { ChipGroup, EmptyState, InlineError, PageTitle, PromiseRow, RowSkeleton, SectionLabel, Text, TopBar, Wash, statusOf, useScrollChrome, useTheme, type ChipOption } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useState } from 'react'
import { View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { refresh, useData, useMode } from '../../lib/api'
import { failBody } from '../../lib/errors'
import { useGapMotion, useMarks } from '../../lib/marks'
import { keyOf, type Item } from '../../lib/types'

type Filter = 'all' | 'me' | 'them' | 'money' | 'settled'

const FILTERS: { value: Filter; label: string; test: (i: Item) => boolean }[] = [
  { value: 'all', label: 'All', test: () => true },
  { value: 'me', label: 'You owe', test: (i) => i.owner === 'me' },
  { value: 'them', label: 'Owed to you', test: (i) => i.owner === 'them' },
  // the server decides what's money (spike/priority.py is_money) and says so in reasons; the app doesn't guess
  { value: 'money', label: 'Money', test: (i) => !!i.reasons?.includes('money') },
  { value: 'settled', label: 'Looks settled', test: (i) => !!i.suggestion },
]

export default function All() {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const router = useRouter()
  const marks = useMarks()
  const gap = useGapMotion() // a row that leaves lets the ones under it slide up
  const [filter, setFilter] = useState<Filter>('all')
  const chrome = useScrollChrome()
  const mode = useMode()
  const { state: preview } = useLocalSearchParams<{ state?: 'empty' | 'error' | 'loading' }>()
  const real = useData<Item[]>('/api/all')
  const { data, error, loading } = preview === 'loading' ? { data: null, error: null, loading: true }
    : preview === 'error' ? { data: null, error: 'preview', loading: false }
    : preview === 'empty' ? { data: [] as Item[], error: null, loading: false } : real
  const every = data ?? []
  const options: ChipOption<Filter>[] = FILTERS.map((f) => ({ value: f.value, label: f.label, count: every.filter(f.test).length }))
    .filter((o) => o.value === 'all' || o.count > 0 || o.value === filter)
  const shown = every.filter(FILTERS.find((f) => f.value === filter)!.test)
  const live = shown.filter((x) => x.live)
  const quiet = shown.filter((x) => !x.live)
  const open = (it: Item) => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.source_message_id) } })
  const row = (it: Item, i: number, group: Item[]) => {
    const st = statusOf(it)
    return (
      <Animated.View key={`${keyOf(it)}:${st}`} {...gap}>
      <PromiseRow item={it} state={st} divider={i < group.length - 1} onPress={() => open(it)} onSettle={() => marks.done(it)}
                  onShowSettled={it.suggestion_item ? () => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.suggestion_item) } }) : undefined}
                  onStillOpen={it.suggestion_item ? () => marks.keep(it) : undefined}
                  trailing={st === 'quiet' ? { label: 'Still on', icon: 'refresh', tone: 'later', onAction: () => marks.keep(it) }
                    : { label: 'Done', icon: 'checkmark', tone: 'success', onAction: () => marks.done(it) }}
                  leading={{ label: 'Not needed', icon: 'close', tone: 'neutralAction', onAction: () => marks.dismiss(it) }} />
      </Animated.View>
    )
  }
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.ScrollView showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: insets.top, paddingBottom: t.layout.tabBarClearance }}>
      <Wash />
      <PageTitle title="All open" subtitle="Everything still open. Quiet ones are assumed done. Swipe one left if it isn’t." />
      {error ? <View style={{ marginTop: t.space.md }}><InlineError title="Couldn’t load your promises." body={failBody(preview ? 'live' : mode)} onRetry={refresh} /></View> : null}
      {every.length ? <View style={{ marginTop: t.space.md }}><ChipGroup scroll label="Show" options={options} value={filter} onChange={setFilter} /></View> : null}
      {loading && !data && !error ? <View style={{ paddingTop: t.layout.sectionGap }}>{[0, 1, 2, 3, 4].map((i) => <RowSkeleton key={i} />)}</View> : null}
      {data && !every.length ? (
        // no section labels over an empty list, so the empty state keeps a section's distance from the title
        <View style={{ paddingTop: t.layout.sectionGap }}>
          <EmptyState title="Nothing is open." body="Promises show up here once soloyolo finds them in your chats." />
        </View>
      ) : null}
      {data && every.length ? <>
      <SectionLabel>{`On today · ${live.length}`}</SectionLabel>
      {live.length ? live.map(row) : <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter }}>None of these are on today.</Text>}
      <Animated.View layout={gap.layout}><SectionLabel>{`Quiet · ${quiet.length}`}</SectionLabel></Animated.View>
      {quiet.length ? quiet.map(row) : <Animated.View layout={gap.layout}><Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter }}>None of these have gone quiet.</Text></Animated.View>}
      </> : null}
    </Animated.ScrollView>
    <TopBar y={chrome.y} title="All open" at={t.space.md + t.type.title.lineHeight} /* where PageTitle's title ends */ />
    </View>
  )
}
