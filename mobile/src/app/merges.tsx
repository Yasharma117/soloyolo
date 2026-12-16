// "Same person?": the pairs of chats soloyolo thinks are one person (spike/identity.py's review queue).
// It only suggests: nothing merges until you say Same person, and that can be undone from the toast.
// With ?with=<id> (a person page's "Same person as…"), it's a picker instead: you choose the other chat yourself,
// then confirm on the same card.
import { CardSkeleton, EmptyState, InlineError, MergeSuggestion, PersonRow, RowSkeleton, Screen, SearchField, useTheme, useToast, type MergePerson } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useState } from 'react'
import { View } from 'react-native'
import { decideMerge, mergeWith, refresh, undoMerge, useData, useMode } from '../lib/api'
import { failBody } from '../lib/errors'
import { isOpen, type MergePair, type PersonSummary } from '../lib/types'

const FAILED = 'Couldn’t save that. Check soloyolo is running on your Mac, then try again.'

export default function Merges() {
  const { with: other } = useLocalSearchParams<{ with?: string }>()
  return other ? <MergeWith id={Number(other)} /> : <Suggestions />
}

function Suggestions() {
  const t = useTheme()
  const mode = useMode()
  const router = useRouter()
  const toast = useToast()
  const { state: preview } = useLocalSearchParams<{ state?: 'empty' | 'error' | 'loading' }>()
  const live = useData<MergePair[]>('/api/merges')
  const s = preview === 'loading' ? { data: null, error: null, loading: true }
    : preview === 'error' ? { data: null, error: 'preview', loading: false }
    : preview === 'empty' ? { data: [], error: null, loading: false } : live
  const [busy, setBusy] = useState<string | null>(null)
  const decide = async (p: MergePair, same: boolean) => {
    setBusy(`${p.a.id}:${p.b.id}`)
    try {
      const id = await decideMerge(p.a.id, p.b.id, same)
      toast.show(same ? 'Chats merged' : 'Kept as two people', id != null ? () => undoMerge(id).catch(() => toast.show(FAILED)) : undefined)
    } catch {
      toast.show(FAILED)
    } finally {
      setBusy(null)
    }
  }
  return (
    <Screen>
      <Screen.Header title="Same person?" subtitle="Chats that look like one person. Merging joins their promises and history."
                     onBack={() => (router.canGoBack() ? router.back() : router.replace('/people'))} />
      <Screen.Body>
        {s.error ? <InlineError title="Couldn’t load the suggestions." body={failBody(preview ? 'live' : mode, ' and up to date')} onRetry={refresh} /> : null}
        {/* cards in a list sit a card gap apart (CardSkeleton brings its own); the body's gap is for sections */}
        {s.loading && !s.data && !s.error ? <View><CardSkeleton /><CardSkeleton /></View> : null}
        {s.data?.length ? (
          <View style={{ gap: t.layout.cardGap }}>
            {s.data.map((p) => (
              <MergeSuggestion key={`${p.a.id}:${p.b.id}`} a={p.a} b={p.b} reasons={p.reasons} busy={busy === `${p.a.id}:${p.b.id}`}
                               onSame={() => decide(p, true)} onDifferent={() => decide(p, false)} />
            ))}
          </View>
        ) : null}
        {s.data && !s.data.length ? <EmptyState title="No one looks like a duplicate." body="When two chats look like the same person, soloyolo asks here before joining them." /> : null}
      </Screen.Body>
    </Screen>
  )
}

const side = (p: PersonSummary): MergePerson => ({ name: p.name, networks: p.networks, messages: p.count, detail: null })

/** "Same person as…": everyone else, searchable; tap one to see the two side by side and confirm. */
function MergeWith({ id }: { id: number }) {
  const mode = useMode()
  const router = useRouter()
  const toast = useToast()
  const people = useData<PersonSummary[]>('/api/people')
  const [q, setQ] = useState('')
  const [pick, setPick] = useState<PersonSummary | null>(null)
  const [busy, setBusy] = useState(false)
  const me = people.data?.find((p) => p.id === id)
  const first = me?.name.split(' ')[0] ?? 'this person'
  const term = q.trim()
  const list = (people.data ?? [])
    .filter((p) => p.id !== id && (!term || p.name.toLowerCase().includes(term.toLowerCase())))
    .sort((a, b) => b.score - a.score)
    .slice(0, 100)
  const leave = () => (router.canGoBack() ? router.back() : router.replace({ pathname: '/person/[id]', params: { id: String(id) } }))
  const join = async () => {
    if (!pick) return
    setBusy(true)
    try {
      const { logId, kept } = await mergeWith(id, pick.id)
      toast.show('Chats merged', () => undoMerge(logId).catch(() => toast.show(FAILED)))
      router.replace({ pathname: '/person/[id]', params: { id: String(kept) } })
    } catch {
      toast.show(FAILED)
    } finally {
      setBusy(false)
    }
  }
  return (
    <Screen>
      <Screen.Header title={pick ? 'Same person?' : 'Pick the other chat'}
                     subtitle={pick ? 'Merging joins their promises and history. You can undo it from the next screen.'
                       : `Choose the chat that is also ${first}. Nothing merges until you say Same person.`}
                     onBack={pick ? () => setPick(null) : leave}>
        {pick ? null : <SearchField value={q} onChangeText={setQ} />}
      </Screen.Header>
      <Screen.Body>
        {people.error ? <InlineError title="Couldn’t load your people." body={failBody(mode)} onRetry={refresh} /> : null}
        {people.loading && !people.data && !people.error ? <View>{[0, 1, 2, 3].map((i) => <RowSkeleton key={i} />)}</View> : null}
        {pick && me ? (
          <MergeSuggestion a={side(me)} b={side(pick)} reasons={[]} busy={busy} onSame={join} onDifferent={() => setPick(null)} />
        ) : null}
        {pick ? null : <View>{list.map((p) => (
          <PersonRow key={p.id} name={p.name} networks={p.networks} last={p.last}
                     youOwe={p.commitments.filter((x) => x.owner === 'me' && isOpen(x)).length}
                     theyOwe={p.commitments.filter((x) => x.owner === 'them' && isOpen(x)).length}
                     onPress={() => setPick(p)} />
        ))}</View>}
        {!pick && people.data && !list.length ? (
          term ? <EmptyState title={`No one called “${term}”.`} body="Check the spelling, or try a first name or a nickname." />
            : <EmptyState title="No one else here yet." body="Other chats show up here once soloyolo has read them." />
        ) : null}
      </Screen.Body>
    </Screen>
  )
}
