// A person, Mesh-style: a sheet with their name and orb, a strip of actions, and three views.
import {
  BottomSheet, Button, ConfirmDialog, EdgeRow, IconButton, InlineError, KeyValueList, KeywordField, NavList, NETWORK_NAME, NetworkIcon, OptionList, PersonHeader,
  PromiseParts, PromiseRow, formatDay, formatDue, plural, RowSkeleton, SectionCard, SectionLabel, Skeleton, SplitBar, Stack, StatusScreen, Surface, Tabs, Text, TimelineEvent, TopBar, Wash, agoText, statusOf, useScrollChrome, useTheme, useToast, withDraft, type Option,
} from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useRef, useState } from 'react'
import { Linking, View } from 'react-native'
import Animated, { scrollTo, useAnimatedRef } from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { scheduleOnUI } from 'react-native-worklets'
import { mute, refresh, useData, useMode } from '../../lib/api'
import { failBody } from '../../lib/errors'
import { useGapMotion, useMarks } from '../../lib/marks'
import { Nudge, waNumber } from '../../lib/nudge'
import { PersonNote } from '../../lib/note'
import { useTrack } from '../../lib/track'
import { isOpen, keyOf, type Item, type Message, type Person } from '../../lib/types'

const MUTE_FAILED = 'Couldn’t change that. Check soloyolo is running on your Mac, then try again.'

type View_ = 'promises' | 'timeline' | 'about'
type Days = '1' | '3' | '7' | '30'

// "Thu, Dec 18", the app's date shape (formatBack), whatever the phone's locale
const day = (n: number) => formatDay(Date.now() / 1000 + n * 86400)

// A promise with a due date is better snoozed past it; one without comes back in three days, like the nudge.
function snoozeOptions(it: Item): Option<Days>[] {
  const pick: Days = it.due ? '7' : '3'
  const why = it.due ? `It’s due ${formatDue(it.due)}, so a week clears it.` : 'The nudge looks again after three quiet days.'
  return ([['1', 'Tomorrow', 'Back on Today first thing.'], ['3', 'In 3 days', 'Gives it a few quiet days.'], ['7', 'Next week', 'Back the same day next week.'], ['30', 'In a month', 'For things that can wait.']] as const)
    .map(([value, label, description]) => ({ value, label, trailing: day(Number(value)),
      // every option says what it means in one line; the pick's line is why it's the pick
      ...(value === pick ? { suggested: why } : { description }) }))
}

export default function PersonScreen() {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const toast = useToast()
  const router = useRouter()
  const marks = useMarks()
  const gap = useGapMotion() // a row that changes height or leaves lets the ones under it slide
  const mode = useMode()
  // `at`: a message to land on in the Timeline (a card's quote on Today)
  const { id, focus, at } = useLocalSearchParams<{ id: string; focus?: string; at?: string }>()
  const [view, setView] = useState<View_>(at ? 'timeline' : 'promises')
  // the message the Timeline scrolls to and lights up; `n` counts jumps, so landing on the same one again scrolls again
  const [jump, setJump] = useState<{ id: number; n: number } | null>(at ? { id: Number(at), n: 1 } : null)
  const scroller = useAnimatedRef<Animated.ScrollView>()
  const spot = useRef<{ list: number | null; row: number | null; landed: number }>({ list: null, row: null, landed: 0 })
  const [asking, setAsking] = useState(false)
  const [catchWords, setCatchWords] = useState<string[]>([]) // muting: words still caught in this chat
  const [catchDraft, setCatchDraft] = useState('') // a word typed but not kept with return: Mute keeps it too
  const [snoozing, setSnoozing] = useState<{ item: Item; days: Days } | null>(null)
  const [nudge, setNudge] = useState<Item | null>(null) // the promise a message is being drafted for
  const tracker = useTrack() // hold a Timeline message to track a promise the reader missed
  const p = useData<Person>(`/api/person/${id}`)
  const thread = useData<Message[]>(`/api/thread/${id}`)
  const person = p.data
  const chrome = useScrollChrome()
  // pinned in the top bar, so it never scrolls away on a long timeline (back stays put)
  const leave = () => (router.canGoBack() ? router.back() : router.replace('/people'))
  const close = <IconButton icon="chevron-down" label="Close" onPress={leave} />
  const top = insets.top + t.size.topBar // content starts under the TopBar
  if (!person && p.missing) {
    // a whole screen with nothing on it is a result, not an inline error
    return <StatusScreen tone="info" title="This person isn’t in soloyolo."
                         body="They may have been merged into someone else, or the link is old."
                         primary={{ label: 'Open People', onPress: () => router.replace('/people') }}
                         secondary={{ label: 'Close', onPress: leave }} />
  }
  if (!person) {
    return (
      <View style={{ flex: 1, backgroundColor: t.color.background }}>
        <View style={{ paddingTop: top }}>
          {p.error ? <InlineError title="Couldn’t load this person." body={failBody(mode)} onRetry={refresh} /> : (
            <>
              {/* PersonHeader's shape at its size and spacing: name, last talked, orb, then the two pills */}
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: t.space.lg, paddingHorizontal: t.layout.gutter, paddingTop: t.space.lg, paddingBottom: t.space.xl }}>
                <View style={{ flex: 1, gap: t.space.sm }}><Skeleton width="70%" height={t.type.title.fontSize} /><Skeleton width="45%" height={t.type.body.fontSize} /></View>
                <Skeleton width={t.size.avatar.xl} height={t.size.avatar.xl} />
              </View>
              <View style={{ flexDirection: 'row', gap: t.space.sm, paddingHorizontal: t.layout.gutter }}>
                {[0, 1].map((i) => <View key={i} style={{ flex: 1 }}><Skeleton width="100%" height={t.size.control.md} /></View>)}
              </View>
              <View style={{ paddingTop: t.layout.sectionGap }}>{[0, 1, 2].map((i) => <RowSkeleton key={i} />)}</View>
            </>
          )}
        </View>
        <TopBar y={chrome.y} leading={close} />
      </View>
    )
  }
  const items: Item[] = person.commitments.map((x) => ({ ...x, person_id: person.id, name: person.name, networks: person.networks }))
  const first = person.name.split(' ')[0]!
  const sources = new Set(items.map((x) => x.source_message_id))
  const phone = waNumber(person)
  const youOwe = items.filter((x) => x.owner === 'me' && isOpen(x)).length
  const theyOwe = items.filter((x) => x.owner === 'them' && isOpen(x)).length
  const closed = items.filter((x) => x.status === 'done' || x.dismissed).length
  const onToday = items.filter((x) => isOpen(x) && x.live).length
  const quietCount = items.filter((x) => isOpen(x) && !x.live).length
  // the one promise worth reading in full: the one you came here for, else the most pressing open one
  const hero = items.find((x) => String(x.source_message_id) === focus && isOpen(x)) ?? items.find((x) => isOpen(x) && x.live) ?? items.find(isOpen)
  // the last row of a group draws no hairline: the next section's space already separates it
  const row = (it: Item, i: number, group: Item[]) => {
    const st = statusOf(it)
    const open = isOpen(it)
    return (
      // keyed by state too: a row swiped done becomes a closed row with other actions, and a fresh row starts shut.
      // Kept as the same row, it stayed swiped open as a grey strip showing only the Undo panel.
      <Animated.View key={`${keyOf(it)}:${st}`} {...gap}>
      <PromiseRow item={it} state={st} showPerson={false} divider={i < group.length - 1} highlighted={String(it.source_message_id) === focus}
                  onPress={open ? () => setSnoozing({ item: it, days: it.due ? '7' : '3' }) : undefined}
                  onSettle={() => marks.done(it)}
                  onShowDone={it.status === 'done' && it.done_message_id && inChat.has(it.done_message_id) ? () => showMe(it.done_message_id!) : undefined}
                  onShowSettled={it.suggestion_item ? () => router.setParams({ focus: String(it.suggestion_item) }) : undefined}
                  onStillOpen={it.suggestion_item ? () => marks.keep(it) : undefined}
                  trailing={!open ? { label: 'Undo', icon: 'arrow-undo', tone: 'neutralAction', onAction: () => marks.undo(it) }
                    : st === 'quiet' ? { label: 'Still on', icon: 'refresh', tone: 'later', onAction: () => marks.keep(it) }
                    : { label: 'Done', icon: 'checkmark', tone: 'success', onAction: () => marks.done(it) }}
                  leading={open ? { label: 'Not needed', icon: 'close', tone: 'neutralAction', onAction: () => marks.dismiss(it) } : undefined} />
      </Animated.View>
    )
  }
  const none = <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter }}>Nothing.</Text>
  const loaded = thread.data ?? []
  // the newest 60, reaching further back when the message to land on is older than those
  const target = jump ? loaded.findIndex((m) => m.id === jump.id) : -1
  const messages = loaded.slice(target >= 0 ? Math.min(target, Math.max(0, loaded.length - 60)) : -60).reverse()
  const inChat = new Set(loaded.map((m) => m.id))
  const closers = new Set(items.flatMap((x) => (x.status === 'done' && x.done_message_id ? [x.done_message_id] : [])))
  // once both the timeline and the row are laid out: scroll so the row sits a little under the top bar
  const land = () => {
    const s = spot.current
    if (!jump || s.landed === jump.n || s.list === null || s.row === null) return
    s.landed = jump.n
    const y = Math.max(0, s.list + s.row - top - t.space.xl)
    scheduleOnUI(() => { 'worklet'; scrollTo(scroller, 0, y, true) })
  }
  const showMe = (msg: number) => {
    spot.current = { ...spot.current, list: null, row: null }
    setJump({ id: msg, n: spot.current.landed + 1 }) // always past the last landing, so it scrolls
    setView('timeline')
  }
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.ScrollView ref={scroller} showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: top, paddingBottom: insets.bottom + t.space.huge }}>
      <Wash />
      <PersonHeader
        name={person.name} network={person.networks[0]} subtitle={`Last talked ${agoText(person.last)}${person.muted ? ' · muted' : ''}`}
        actions={[
          { label: 'Open chat', disabled: !phone, onPress: () => phone && Linking.openURL(`https://wa.me/${phone}`) },
          { label: person.muted ? 'Unmute' : 'Mute',
            onPress: async () => {
              if (!person.muted) { setCatchWords([]); setCatchDraft(''); return setAsking(true) }
              try { await mute(person.id, false); toast.show('Chat unmuted') } catch { toast.show(MUTE_FAILED) }
            } },
        ]}
      />
      <ConfirmDialog open={asking} destructive title={`Mute ${first}?`}
                     body={`${first}’s promises leave Today and soloyolo stops reading this chat. You can unmute it anytime.`}
                     confirmLabel="Mute chat" onCancel={() => setAsking(false)}
                     onConfirm={async () => {
                       setAsking(false)
                       try { await mute(person.id, true, withDraft(catchWords, catchDraft)); toast.show('Chat muted') } catch { toast.show(MUTE_FAILED) }
                     }}>
        <KeywordField label="Still catch these words" words={catchWords} onChange={setCatchWords} onDraft={setCatchDraft} suggestions={['₹', 'rent', 'pay']}
                      placeholder="A word, then return" hint="Optional. Messages here that say one of these are still read for promises. The rest stay unread." />
      </ConfirmDialog>
      {person.muted && person.mute_keywords?.length ? (
        <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter, marginTop: t.space.sm }}>
          {`Muted. Still reading messages that say ${person.mute_keywords.map((w) => `“${w}”`).join(', ').replace(/, ([^,]*)$/, ' or $1')}.`}
        </Text>
      ) : null}
      <BottomSheet open={!!snoozing} onClose={() => setSnoozing(null)} title="Snooze until" subtitle={snoozing?.item.action}
                   footer={<Button label="Snooze" variant="primary" onPress={() => {
                     if (snoozing) void marks.snooze(snoozing.item, Number(snoozing.days))
                     setSnoozing(null)
                   }} />}>
        {snoozing ? <OptionList label="Snooze until" options={snoozeOptions(snoozing.item)} value={snoozing.days}
                                onChange={(days) => setSnoozing({ ...snoozing, days })} /> : null}
      </BottomSheet>
      <View style={{ marginTop: t.space.lg }}>
        <Tabs value={view} onChange={(v) => { setView(v); setJump(null) }} items={[{ key: 'promises', label: 'Promises' }, { key: 'timeline', label: 'Timeline' }, { key: 'about', label: 'About' }]} />
      </View>
      {view === 'promises' && (
        <>
          {hero ? (
            <View style={{ marginHorizontal: t.layout.gutter, marginTop: t.layout.sectionGap, gap: t.space.sm }}>
              <Surface><PromiseParts item={hero} /></Surface>
              <View style={{ alignItems: 'flex-start' }}>
                {/* soft, not ghost: its pill's edge sits on the card's edge, where a ghost's words floated 12 in */}
                <Button label="Draft a message" size="sm" variant="soft" icon="paper-plane-outline" onPress={() => setNudge(hero)} />
              </View>
            </View>
          ) : null}
          <SectionLabel>You owe</SectionLabel>
          {items.filter((x) => x.owner === 'me').map(row)}
          {!items.some((x) => x.owner === 'me') && none}
          <Animated.View layout={gap.layout}><SectionLabel>{`${first} owes you`}</SectionLabel></Animated.View>
          {items.filter((x) => x.owner === 'them').map(row)}
          {!items.some((x) => x.owner === 'them') && none}
          {items.some(isOpen) ? (
            <Animated.View layout={gap.layout}>
              <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter, paddingTop: t.space.lg }}>
                Tap an open one to snooze it. Swipe left when it’s done, right if it’s not needed.
              </Text>
            </Animated.View>
          ) : null}
        </>
      )}
      {view === 'timeline' && (
        <View style={{ paddingTop: t.layout.sectionGap }} onLayout={(e) => { spot.current.list = e.nativeEvent.layout.y; land() }}>
          {thread.error ? <InlineError title="Couldn’t load the chat." body={failBody(mode)} onRetry={refresh} /> : null}
          {messages.map((m, i) => (
            <View key={m.id} onLayout={m.id === jump?.id ? (e) => { spot.current.row = e.nativeEvent.layout.y; land() } : undefined}>
              <TimelineEvent who={first} text={m.text} ts={m.ts} fromMe={!!m.from_me} call={m.text === '[call]'} isSource={sources.has(m.id)}
                             isDone={closers.has(m.id)} highlighted={m.id === jump?.id} last={i === messages.length - 1}
                             onLongPress={tracker.hold({ person, items, sources }, m)} />
            </View>
          ))}
          {thread.loading && !thread.data && !thread.error ? [0, 1, 2].map((i) => <RowSkeleton key={i} />) : null}
          {thread.data && !messages.length ? (
            <Text variant="small" tone="tertiary" style={{ paddingHorizontal: t.layout.gutter }}>{`No messages with ${first} yet. They show up here once soloyolo reads this chat.`}</Text>
          ) : null}
        </View>
      )}
      {view === 'about' && (
        <View style={{ gap: t.layout.sectionGap, paddingTop: t.layout.sectionGap }}>
          <SectionCard title={`So far with ${first}`}>
            <Stack pad="lg">
              {closed + onToday + quietCount ? (
                <SplitBar parts={[{ label: 'Closed', value: closed, color: 'series1' }, { label: 'On today', value: onToday, color: 'series2' },
                                  { label: 'Quiet, assumed done', value: quietCount, color: 'series3' }]} />
              ) : (
                // with nothing to split, the bar is an empty grey block over three zeros: say it in words instead
                <Text variant="body" tone="secondary">{`Nothing closed, on today or quiet with ${first} yet.`}</Text>
              )}
            </Stack>
          </SectionCard>
          <Text variant="body" tone="secondary" style={{ paddingHorizontal: t.layout.gutter }}>
            {/* when you last talked is the header's subtitle already, so this says only what's owed */}
            {`You owe ${first} ${youOwe ? plural(youOwe, 'thing') : 'nothing'} and ${first} owes you ${theyOwe ? plural(theyOwe, 'thing') : 'nothing'}.`}
          </Text>
          <PersonNote key={person.id} personId={person.id} first={first} />
          {person.attributes.length ? (
            <SectionCard title="Properties">
              <KeyValueList items={person.attributes.map((a) => ({ label: a.key[0]!.toUpperCase() + a.key.slice(1), value: a.value }))} />
            </SectionCard>
          ) : null}
          {person.edges?.length ? (
            <SectionCard title={`Who ${first} knows`}>
              {person.edges.map((e, i) => {
                const other = e.src === person.id ? e.dst : e.src
                return <EdgeRow key={e.id} first={i === 0} from={e.src_name} to={e.dst_name} kind={e.kind} note={e.note} quote={e.quote} ts={e.ts}
                                onPress={() => router.push({ pathname: '/person/[id]', params: { id: String(other) } })} />
              })}
            </SectionCard>
          ) : null}
          <SectionCard title="Sources">
            <NavList rows={person.handles.map((h) => ({ key: `${h.network}${h.address}`, lead: <NetworkIcon network={h.network} size="md" />,
                                                         label: NETWORK_NAME[h.network] ?? h.network, description: h.address }))} />
          </SectionCard>
          <SectionCard>
            <NavList rows={[{ icon: 'link-outline', label: 'Same person as…', description: `Join ${first}’s chat with another chat of theirs`,
                              onPress: () => router.push({ pathname: '/merges', params: { with: String(person.id) } }) }]} />
          </SectionCard>
        </View>
      )}
    </Animated.ScrollView>
    <Nudge item={nudge} onClose={() => setNudge(null)} />
    {tracker.ui({ person, items, sources })}
    <TopBar y={chrome.y} title={person.name} at={70} leading={close} />
    </View>
  )
}
