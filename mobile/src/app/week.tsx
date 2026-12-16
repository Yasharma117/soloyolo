// The week's review: what you closed, what settled without you, and what went quiet (/api/week).
import { EmptyState, InlineError, PromiseRow, RowSkeleton, Screen, SectionLabel, Skeleton, Surface, WeekReview, formatDate, statusOf, useTheme } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useState } from 'react'
import { View } from 'react-native'
import { refresh, useData, useMode } from '../lib/api'
import { failBody } from '../lib/errors'
import { keyOf, type Item, type Week } from '../lib/types'

/** The review while it loads: a card at WeekReview's size (the dates, the sentence, the split and its key), then rows. */
function WeekSkeleton() {
  const t = useTheme()
  return (
    <View style={{ gap: t.layout.sectionGap }}>
      <Surface style={{ marginHorizontal: t.layout.gutter, gap: t.space.lg }}>
        <View style={{ gap: t.space.sm }}>
          <Skeleton width="35%" height={t.space.md} />
          <Skeleton width="90%" height={t.space.xxl} /><Skeleton width="55%" height={t.space.xxl} />
        </View>
        <View style={{ gap: t.space.sm }}>
          <Skeleton width="100%" height={t.size.tile} />
          <View style={{ gap: t.space.xs }}><Skeleton width="45%" /><Skeleton width="55%" /><Skeleton width="40%" /></View>
        </View>
      </Surface>
      <View>{[0, 1, 2].map((i) => <RowSkeleton key={i} />)}</View>
    </View>
  )
}

export default function WeekScreen() {
  const mode = useMode()
  const router = useRouter()
  const { state: preview } = useLocalSearchParams<{ state?: 'empty' | 'error' | 'loading' }>()
  const [openedAt] = useState(() => Date.now() / 1000) // the clock is read once, when the screen opens
  const live = useData<Week>('/api/week')
  const s = preview === 'loading' ? { data: null, error: null, loading: true }
    : preview === 'error' ? { data: null, error: 'preview', loading: false }
    : preview === 'empty' ? { data: { since: openedAt - 7 * 86400, done: [], settled: [], quiet: [] }, error: null, loading: false } : live
  const w = s.data
  const open = (it: Item) => router.push({ pathname: '/person/[id]', params: { id: String(it.person_id), focus: String(it.source_message_id) } })
  const list = (title: string, items: Item[]) => items.length ? (
    <>
      <SectionLabel>{`${title} · ${items.length}`}</SectionLabel>
      {items.map((it, i) => <PromiseRow key={keyOf(it)} item={it} state={statusOf(it)} divider={i < items.length - 1} onPress={() => open(it)} />)}
    </>
  ) : null
  return (
    <Screen>
      <Screen.Header title="This week" subtitle="What closed in the last seven days, and what went quiet." onBack={() => (router.canGoBack() ? router.back() : router.replace('/'))} />
      <Screen.Body>
        {s.error ? <InlineError title="Couldn’t load this week." body={failBody(preview ? 'live' : mode, ' and up to date')} onRetry={refresh} /> : null}
        {s.loading && !w && !s.error ? <WeekSkeleton /> : null}
        {w && !w.done.length && !w.settled.length && !w.quiet.length ? (
          // an all-zero review would say the same thing as this, over an empty bar
          <EmptyState title="Nothing closed or went quiet this week." body="Things you mark done, and things the chat settles, show up here." />
        ) : w ? (
          // one column with no gap of its own: each list's SectionLabel brings the section gap above it, so the
          // body's gap would double it (48 instead of 24, as on Today)
          <View>
            <WeekReview range={`${formatDate(w.since)} to ${formatDate(openedAt)}`} done={w.done.length} settled={w.settled.length} quiet={w.quiet.length} />
            {list('Done by you', w.done)}
            {list('Settled without you', w.settled)}
            {list('Went quiet', w.quiet)}
          </View>
        ) : null}
      </Screen.Body>
    </Screen>
  )
}
