import { agoText, Avatar, NavList, PageTitle, SectionCard, SegmentedControl, SourceRow, Stack, StatRow, StatTile, Text, TopBar, Wash, formatCompact, useScrollChrome, useTheme, type IconName } from '@soloyolo/design-system'
import { useRouter } from 'expo-router'
import { Platform, View } from 'react-native'
import Animated from 'react-native-reanimated'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useConnection, useData, useMode } from '../../lib/api'
import { useAppearance, type Appearance } from '../../lib/appearance'
import type { MergePair, Status } from '../../lib/types'

type Src = { icon: IconName; name: string; state: string; tone: 'on' | 'off' | 'hold'; note: string }

export default function Sources() {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const router = useRouter()
  const mode = useMode()
  const conn = useConnection()
  const chrome = useScrollChrome()
  const look = useAppearance()
  const { data: s } = useData<Status>('/api/status')
  const pairs = useData<MergePair[]>('/api/merges').data
  const has = Object.fromEntries((s?.networks ?? []).map((n) => [n.network, n]))
  const groups = (s?.groups ?? []).reduce((a, g) => a + g.lines, 0)
  const imported = (n: string, icon: IconName, name: string, how: string): Src => has[n]
    ? { icon, name, state: `imported ${agoText(has[n]!.last)}`, tone: 'on', note: `${has[n]!.messages.toLocaleString()} messages` }
    : { icon, name, state: 'not imported', tone: 'off', note: how }
  const messages: Src[] = [
    has.whatsapp
      ? { icon: 'logo-whatsapp', name: 'WhatsApp', state: `synced ${agoText(has.whatsapp.last)}`, tone: 'on',
          note: `${has.whatsapp.messages.toLocaleString()} messages${groups ? ` · ${groups.toLocaleString()} lines from groups, read for context` : ''}` }
      : { icon: 'logo-whatsapp', name: 'WhatsApp', state: 'not linked', tone: 'off', note: 'Link it from Set up' },
    imported('linkedin', 'logo-linkedin', 'LinkedIn', 'From your data export'),
    imported('instagram', 'logo-instagram', 'Instagram', 'From your data export (JSON)'),
    imported('x', 'logo-x', 'X', 'From your archive'),
    { icon: 'logo-slack', name: 'Slack', state: 'on hold', tone: 'hold', note: 'Work Slack: waiting on your employer’s written OK' },
    { icon: 'notifications-outline', name: 'Android notifications', state: 'not set up', tone: 'off', note: 'Catches people chasing you on any app' },
  ]
  const daily: Src[] = [
    { icon: 'paper-plane-outline', name: 'Telegram', state: s?.telegram ? 'paired' : 'not paired', tone: s?.telegram ? 'on' : 'off',
      note: s?.telegram ? 'Today’s promises at 07:30, with Done, Not needed and Still on' : 'Pair it from Set up' },
    { icon: 'reader-outline', name: 'Reading', state: s?.last_read ? agoText(s.last_read) : 'never', tone: s?.last_read ? 'on' : 'off',
      note: 'Claude reads the chats that changed, every 30 minutes' },
  ]
  const group = (title: string, rows: Src[]) => (
    <SectionCard title={title}>
      {rows.map((r, i) => <SourceRow key={r.name} {...r} last={i === rows.length - 1} />)}
    </SectionCard>
  )
  return (
    <View style={{ flex: 1, backgroundColor: t.color.background }}>
    <Animated.ScrollView showsVerticalScrollIndicator={false} onScroll={chrome.onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: insets.top, paddingBottom: t.layout.tabBarClearance }}>
      <Wash />
      {/* sections are spaced by the parent's gap; each card carries its own label on the rows' edge */}
      <View style={{ gap: t.layout.sectionGap }}>
        <View style={{ gap: t.space.md }}>
          <PageTitle title="Sources" subtitle={mode === 'live' ? `Where soloyolo reads from. Connected to ${conn.url}.` : 'Where soloyolo reads from. Showing the demo: soloyolo on your computer isn’t reachable.'} />
          {s ? (
            <StatRow>
              <StatTile label="Messages read" value={formatCompact(s.networks.reduce((a, n) => a + n.messages, 0))} />
              <StatTile label="Sources on" value={String(s.networks.length)} hint={`of ${messages.length}`} />
              <StatTile label="Last read" value={s.last_read ? agoText(s.last_read) : 'never'} tone={s.last_read ? 'primary' : 'danger'} />
            </StatRow>
          ) : null}
        </View>
        <SectionCard title="Review">
          <NavList rows={[
            { icon: 'people-outline', label: 'Same person?', description: 'Chats that look like one person', value: pairs?.length ? String(pairs.length) : undefined, onPress: () => router.push('/merges') },
            { icon: 'sparkles', label: 'This week', description: 'What closed and what went quiet', onPress: () => router.push('/week') },
            { icon: 'settings-outline', label: 'Set up', description: 'WhatsApp, Telegram and your exports', onPress: () => router.push('/welcome') },
            ...(Platform.OS === 'web' ? [] : [{ icon: 'desktop-outline' as const, label: 'Your soloyolo', description: conn.paired ? conn.url : 'Connect this phone to your computer',
                value: conn.lost ? 'Disconnected' : undefined, onPress: () => router.push('/pair') }]),
          ]} />
        </SectionCard>
        {group('Messages', messages)}
        {group('Every morning', daily)}
        <SectionCard title="Appearance">
          <Stack pad="lg">
            <SegmentedControl<Appearance> label="Appearance" value={look.appearance} onChange={look.set}
                                          options={[{ value: 'system', label: 'Match phone' }, { value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]} />
          </Stack>
        </SectionCard>
        <SectionCard title="Privacy">
          <Stack pad="lg">
            <Text variant="body" tone="secondary">
              {s?.disclosures.length
                ? `Text from your store has been sent to: ${s.disclosures.join(', ')}. Each send is logged before it happens.`
                : 'No text from your store has left your Mac.'}
            </Text>
          </Stack>
        </SectionCard>
        {s?.muted.length ? (
          <SectionCard title="Muted">
            <NavList rows={s.muted.map((m) => ({ key: String(m.id), lead: <Avatar name={m.name} size="sm" />, label: m.name, description: 'Open to unmute',
                                                  onPress: () => router.push({ pathname: '/person/[id]', params: { id: String(m.id) } }) }))} />
          </SectionCard>
        ) : null}
        <SectionCard title="For builders">
          <NavList rows={[
            { icon: 'color-palette-outline', label: 'Design system', onPress: () => router.push('/design') },
            { icon: 'albums-outline', label: 'Every screen', onPress: () => router.push('/screens') },
          ]} />
        </SectionCard>
      </View>
    </Animated.ScrollView>
    <TopBar y={chrome.y} title="Sources" at={t.space.md + t.type.title.lineHeight} /* where PageTitle's title ends */ />
    </View>
  )
}
