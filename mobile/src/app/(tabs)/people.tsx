import { EmptyState, InlineError, PageTitle, PersonRow, RowSkeleton, SearchField, SectionLabel, TopBar, Wash, useScrollChrome, useTheme } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useMemo, useState } from 'react'
import { View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { refresh, useData, useMode } from '../../lib/api'
import { failBody } from '../../lib/errors'
import { isOpen, type PersonSummary } from '../../lib/types'

export default function People() {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const router = useRouter()
  const [q, setQ] = useState('')
  const chrome = useScrollChrome()
  const mode = useMode()
  const { state: preview } = useLocalSearchParams<{ state?: 'empty' | 'error' | 'loading' }>()
  const real = useData<PersonSummary[]>('/api/people')
  const { data, error, loading } = preview === 'loading' ? { data: null, error: null, loading: true }
    : preview === 'error' ? { data: null, error: 'preview', loading: false }
    : preview === 'empty' ? { data: [] as PersonSummary[], error: null, loading: false } : real
  const term = q.trim()
  const list = useMemo(() => (data ?? [])
    .filter((p) => !p.muted && (!term || p.name.toLowerCase().includes(term.toLowerCase())))
    .sort((a, b) => b.score - a.score)
    .slice(0, 150), [data, term])
  // everyone is muted: the chats were read, so "no one here yet" would be wrong
  const allMuted = !!data?.length && data.every((p) => p.muted)
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.FlatList
      showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16}
      contentContainerStyle={{ paddingTop: insets.top, paddingBottom: t.layout.tabBarClearance }}
      data={list}
      keyExtractor={(p) => String(p.id)}
      keyboardDismissMode="on-drag"
      ListHeaderComponent={
        <View>
          <Wash />
          <PageTitle title="People" subtitle="Everyone you talk to, closest first, with what you owe each other." />
          {error ? <View style={{ marginTop: t.space.md }}><InlineError title="Couldn’t load your people." body={failBody(preview ? 'live' : mode)} onRetry={refresh} /></View> : null}
          <View style={{ paddingHorizontal: t.layout.gutter, marginTop: t.space.md }}><SearchField value={q} onChangeText={setQ} /></View>
          {list.length || (!data && !error) ? <SectionLabel>{term ? 'Matches' : 'Closest first'}</SectionLabel> : null}
          {loading && !data && !error ? [0, 1, 2, 3, 4, 5].map((i) => <RowSkeleton key={i} />) : null}
        </View>
      }
      ListEmptyComponent={data && !error ? (
        // no section label over an empty list, so the empty state keeps the section's distance from the search field
        <View style={{ paddingTop: t.layout.sectionGap }}>{term
          ? <EmptyState title={`No one called “${term}”.`} body="Check the spelling, or try a first name or a nickname." />
          : allMuted
            ? <EmptyState title="Everyone here is muted." body="Muted people stay off this list. You can unmute them under Muted on the Sources tab." />
            : <EmptyState title="No one here yet." body="People show up once soloyolo has read your chats." />}</View>
      ) : undefined}
      renderItem={({ item: p, index }) => (
        <PersonRow name={p.name} networks={p.networks} last={p.last} divider={index < list.length - 1}
                   youOwe={p.commitments.filter((x) => x.owner === 'me' && isOpen(x)).length}
                   theyOwe={p.commitments.filter((x) => x.owner === 'them' && isOpen(x)).length}
                   onPress={() => router.push({ pathname: '/person/[id]', params: { id: String(p.id) } })} />
      )}
    />
    <TopBar y={chrome.y} title="People" at={t.space.md + t.type.title.lineHeight} /* where PageTitle's title ends */ />
    </View>
  )
}
