// First run: the three things that make soloyolo work, in order, and what else is set up from here. WhatsApp links
// here (your number, then the code WhatsApp gives, typed on your phone). Your own Telegram chats link here too (a code,
// then the password if one is set); the morning message is still paired on the Mac. Exports found in Downloads are read
// from here (spike/setup.py), and so is reading the chats for promises, which says when it sends text to Claude.
// With a soloyolo too old for /api/setup, each step shows what to run instead. ?state=new previews it with nothing set up.
import { Banner, Button, ConfirmDialog, Divider, QRCode, Loader, NavList, ReadTicks, Row, Stack, Text, NetworkIcon, OnboardingStep, PairingCode, Screen, SectionCard, StepHeader, Surface, TextField, formatCount, formatRelative, plural, useTheme, useToast, type StepState } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useEffect, useState } from 'react'
import { Platform, View } from 'react-native'
import { liveToken, phoneCode, refresh, revokePhone, setupAct, stopRead, useData } from '../lib/api'
import { NETWORK_NAMES, type LiveStatus, type PersonSummary, type PhoneCode, type PhoneStatus, type SetupStatus, type Status } from '../lib/types'

const SCAN = (url: string) => [`Or open soloyolo on your phone, tap Connect and type ${url}.`, 'Then type this code. It works once, for 10 minutes.']
const STEPS = ['Link WhatsApp', 'Morning message on Telegram', 'Import your other chats'] as const
const ON_PHONE = ['On your phone, open WhatsApp, then Linked devices.', 'Tap Link a device, then Link with phone number instead.', 'Type this code. It works for a few minutes.']

export default function Welcome() {
  const t = useTheme()
  const router = useRouter()
  const toast = useToast()
  const { state: preview } = useLocalSearchParams<{ state?: 'new' }>()
  const live = useData<Status>('/api/status').data
  const setup = useData<SetupStatus>('/api/setup').data
  const [phone, setPhone] = useState('')
  const [asking, setAsking] = useState(false)
  const [tgPhone, setTgPhone] = useState('')
  const [tgCode, setTgCode] = useState('')
  const extension = useData<LiveStatus>('/api/live/status').data
  const [token, setToken] = useState<string | null>(null)
  // The Phone card: only in the browser on the computer soloyolo runs on (a phone can't pair more phones).
  const phones = useData<PhoneStatus>('/api/phone').data
  const [shown, setShown] = useState<{ code: PhoneCode; had: number } | null>(null) // the code on screen, and how many phones there were then
  const [revoking, setRevoking] = useState<PhoneStatus['devices'][number] | null>(null)
  const paired = phones?.devices.length ?? 0
  const pcode = shown && paired <= shown.had ? shown.code : null // a phone used it: stop showing it
  const justPaired = !!shown && paired > shown.had
  const showCode = async () => {
    try { setShown({ code: await phoneCode(), had: paired }) } catch (e) { toast.show(e instanceof Error && e.message ? e.message : 'Couldn’t make a code. Check soloyolo is running, then try again.') }
  }
  useEffect(() => { // the code dies after 10 minutes; don't leave a dead one up
    if (!shown) return
    const id = setTimeout(() => setShown(null), shown.code.expires_in * 1000)
    return () => clearTimeout(id)
  }, [shown])
  // a token alone isn't pairing: until the extension has reported once, keep showing how to pair it
  const heard = Object.values(extension?.networks ?? {}).some((x) => x && (x.enabled !== null || x.ok || x.error))
  const s = preview === 'new' ? { networks: [], telegram: false } : live
  const has = Object.fromEntries((s?.networks ?? []).map((n) => [n.network, n]))
  const wa = setup?.whatsapp
  const exports = ['linkedin', 'instagram', 'x'].filter((n) => has[n])
  const files = setup?.exports ?? []
  const linked = !!has.whatsapp || !!wa?.linked || wa?.state === 'linked'
  const done = [linked, !!s?.telegram, exports.length > 0]
  const at = done.indexOf(false) // the first one not done is the one you're on
  const state = (i: number): StepState => (done[i] ? 'done' : i === at ? 'now' : 'later')
  const check = { label: 'Check again', onPress: refresh }
  // while WhatsApp is being asked for a code, or waiting for you to type it, look again every two seconds
  const read = preview === 'new' ? undefined : setup?.read
  // each chat the pass has read, named from your own list (the Mac sends ids and counts only)
  const people = useData<PersonSummary[]>('/api/people').data
  const ticks = (read?.chats ?? []).map((c, i) => ({ key: `${c.person_id}:${i}`, name: people?.find((p) => p.id === c.person_id)?.name ?? 'A chat', found: c.new, failed: c.failed }))
  const [showChats, setShowChats] = useState(false)
  const unread = preview === 'new' ? 0 : setup?.unread ?? 0
  const tg = setup?.telegram
  const tgAsks = tg?.state === 'code' || tg?.state === 'password' || tg?.state === 'checking'
  const waiting = !!pcode || wa?.state === 'starting' || wa?.state === 'code' || read?.state === 'reading' || tg?.state === 'starting' || tg?.state === 'checking'
  useEffect(() => {
    if (!waiting) return
    const id = setInterval(refresh, 2000)
    return () => clearInterval(id)
  }, [waiting])
  const act = async (what: 'whatsapp' | 'sync' | 'import' | 'read' | 'telegram' | 'telegram-code', body = {}) => {
    setAsking(true)
    try {
      await setupAct(what, body)
    } catch (e) {
      toast.show(e instanceof Error && e.message ? e.message : 'Couldn’t reach soloyolo on your Mac. Check it’s running, then try again.')
    } finally {
      setAsking(false)
    }
  }
  return (
    <Screen>
      <Screen.Header title="Set up soloyolo" subtitle="Three steps. This screen updates as each one finishes." onBack={router.canGoBack() ? router.back : undefined}>
        {/* the step you're on, by name, as the catalog shows it: "Step 2 of 3 · Morning message on Telegram", never "Step 0 of 3" */}
        <StepHeader step={at < 0 ? STEPS.length : at + 1} total={STEPS.length} label={at < 0 ? 'All set' : STEPS[at]} />
      </Screen.Header>
      <Screen.Body>
        {wa?.linked && !wa.syncing && wa.state !== 'starting' ? (
          <View style={{ paddingHorizontal: t.layout.gutter }}>
            <Banner tone="warning" title="WhatsApp isn’t syncing" body="It’s linked, but nothing is reading new messages right now."
                    action={{ label: 'Start syncing', onPress: () => act('sync') }} />
          </View>
        ) : null}
        <OnboardingStep n={1} icon="logo-whatsapp" title={STEPS[0]} state={state(0)}
                        body="soloyolo reads your chats to find what you said you’d do, and what people said they’d do for you."
                        how={setup ? undefined : 'connectord link --phone 91…'}
                        doneNote={has.whatsapp ? `${formatCount(has.whatsapp.messages)} messages read` : 'Linked. Your chats are coming in.'}
                        action={!setup ? check : wa?.state === 'code' || wa?.state === 'starting' ? undefined
                          : { label: 'Get code', onPress: () => act('whatsapp', { phone }), loading: asking, disabled: phone.replace(/\D/g, '').length < 8 }}>
          {setup && wa?.state === 'error' && wa.message ? <Banner tone="danger" title="WhatsApp didn’t link" body={wa.message} /> : null}
          {setup && wa?.state === 'starting' ? <Loader label="Asking WhatsApp for a code..." /> : null}
          {setup && wa?.state === 'code' && wa.code ? <PairingCode code={wa.code} steps={ON_PHONE} /> : null}
          {setup && wa?.state !== 'code' && wa?.state !== 'starting' ? (
            <TextField label="Your WhatsApp number" value={phone} onChangeText={setPhone} placeholder="919800000000" keyboardType="phone-pad"
                       hint="With the country code. WhatsApp shows soloyolo as a linked device, like WhatsApp Web." />
          ) : null}
        </OnboardingStep>
        {read && (unread || read.state !== 'idle') ? (
          <SectionCard title="Find your promises">
            <Stack pad="lg" gap="md">
              {read.state === 'reading' ? (
                <>
                  <Loader label={read.stopping ? 'Stopping after this chat...'
                    : read.total ? `Reading chat ${Math.min(read.done + 1, read.total)} of ${read.total}...` : 'Looking for chats with new messages...'} />
                  <ReadTicks ticks={ticks} />
                  {read.chats ? <Button label="Stop" variant="secondary" disabled={!!read.stopping} onPress={async () => {
                    try { await stopRead() } catch { toast.show('Couldn’t reach soloyolo on your Mac. Check it’s running, then try again.') }
                  }} /> : null}
                </>
              ) : (
                <>
                  {read.state === 'done' ? (
                    <Text variant="bodyStrong">{read.stopped
                      ? `Stopped after ${plural(read.done, 'chat')}. ${read.new ? `${plural(read.new, 'new promise')} found.` : 'Nothing new in them.'}`
                      : read.done ? `Read ${plural(read.done, 'chat')}. ${read.new ? `${plural(read.new, 'new promise')} found.` : 'Nothing new in them.'}` : 'Nothing new to read.'}</Text>
                  ) : null}
                  {read.state !== 'idle' && ticks.length ? (
                    <>
                      {showChats ? <ReadTicks ticks={ticks} /> : null}
                      <Button label={showChats ? 'Hide each chat' : 'Show each chat'} variant="ghost" onPress={() => setShowChats(!showChats)} />
                    </>
                  ) : null}
                  {read.state === 'error' ? <Banner tone="danger" title="Your chats weren’t read" body={read.message ?? 'Try again.'} /> : null}
                  {unread ? (
                    <>
                      <Text variant="body" tone="secondary">
                        {`${plural(unread, 'chat has', 'chats have')} messages soloyolo hasn’t read${read.state === 'done' ? ' yet. It reads 15 at a time' : ''}. Claude reads best, and that sends the text of those chats to Claude through your Claude login. Reading on this Mac sends nothing and misses more.`}
                      </Text>
                      {setup?.claude ? null : <Text variant="small" tone="tertiary">Claude Code isn’t installed on this Mac. Install it and log in to read with Claude.</Text>}
                      <Row gap="sm" wrap>
                        <Button label="Read with Claude" variant="primary" disabled={!setup?.claude || asking} onPress={() => act('read', { extractor: 'claude-code' })} />
                        <Button label="Read on Mac" disabled={asking} onPress={() => act('read', { extractor: 'heuristic' })} />
                      </Row>
                    </>
                  ) : null}
                </>
              )}
            </Stack>
          </SectionCard>
        ) : null}
        <OnboardingStep n={2} icon="paper-plane-outline" title={STEPS[1]} state={state(1)} action={check}
                        body="Each morning at 07:30 you get the one to three things that matter today, with Done and Not needed under each."
                        how="python -m spike telegram pair" doneNote="Morning message at 07:30" />
        <OnboardingStep n={3} icon="cloud-upload-outline" title={STEPS[2]} state={state(2)} action={files.length ? undefined : check}
                        body={files.length ? 'These exports are in Downloads on your Mac. Pick one to read it.'
                          : 'LinkedIn, Instagram and X come from their data exports. Request one, save it to Downloads on your Mac, and it shows up here.'}
                        how={setup ? undefined : 'python -m spike import-linkedin <folder>'} doneNote={exports.map((n) => NETWORK_NAMES[n]).join(', ')} />
        {tg && preview !== 'new' ? (
          <SectionCard title="Telegram chats">
            <Stack pad="lg" gap="md">
              {tg.linked || tg.state === 'linked' ? <Text variant="bodyStrong">Linked. Your Telegram chats are coming in.</Text>
                : !tg.ready ? (
                  <Text variant="body" tone="secondary">Reading your Telegram chats needs your own api_id and api_hash from my.telegram.org. docs/TELEGRAM.md has the steps.</Text>
                ) : tg.state === 'starting' ? <Loader label="Asking Telegram for a code..." />
                : tgAsks ? (
                  <>
                    <TextField label={tg.state === 'password' ? 'Two-step password' : 'Code from Telegram'} value={tgCode} onChangeText={setTgCode}
                               keyboardType={tg.state === 'password' ? 'default' : 'number-pad'} secureTextEntry={tg.state === 'password'} autoComplete="off"
                               error={tg.message ?? undefined}
                               hint={tg.state === 'password' ? (tg.hint ? `Your hint: ${tg.hint}` : 'The one you set in Telegram.') : 'Telegram sent it to your Telegram app.'} />
                    <Button label="Link" variant="primary" loading={tg.state === 'checking'} disabled={!tgCode.trim()}
                            onPress={async () => { await act('telegram-code', { code: tgCode }); setTgCode('') }} />
                  </>
                ) : (
                  <>
                    {tg.state === 'error' && tg.message ? <Banner tone="danger" title="Telegram didn’t link" body={tg.message} /> : null}
                    <Text variant="body" tone="secondary">soloyolo reads your one-to-one Telegram chats too. It never sends or marks anything read.</Text>
                    <TextField label="Your Telegram number" value={tgPhone} onChangeText={setTgPhone} placeholder="919800000000" keyboardType="phone-pad" hint="With the country code." />
                    <Button label="Get code" variant="primary" loading={asking} disabled={tgPhone.replace(/\D/g, '').length < 8} onPress={() => act('telegram', { phone: tgPhone })} />
                  </>
                )}
            </Stack>
          </SectionCard>
        ) : null}
        {extension && preview !== 'new' ? (
          <SectionCard title="Browser extension">
            {heard ? (
              <NavList rows={(['linkedin', 'instagram', 'x'] as const).map((n) => {
                const x = extension.networks[n]
                return {
                  key: n, lead: <NetworkIcon network={n} size="lg" />, label: NETWORK_NAMES[n],
                  description: !x?.enabled ? 'Switch it on in the extension’s options.'
                    : x.error ? x.error : x.ok ? `Synced ${formatRelative(x.ok)}${x.summary ? `. ${x.summary}` : ''}` : 'Waiting for its first sync',
                  value: !x?.enabled ? 'Off' : x.error ? 'Stopped' : x.ok ? 'On' : undefined,
                }
              })} />
            ) : (
              <Stack pad="lg" gap="md">
                <Text variant="body" tone="secondary">
                  The soloyolo extension for Chrome keeps LinkedIn, and if you switch them on Instagram and X, in sync using the session already open in your browser. It only reads.
                </Text>
                {token ? (
                  <>
                    <Surface variant="raised" radius="lg" padded={false} style={{ padding: t.space.md, gap: t.space.xxs }}>
                      <Text variant="label" tone="tertiary">Pairing token</Text>
                      <Text variant="smallStrong" selectable>{token}</Text>
                    </Surface>
                    <Text variant="small" tone="tertiary">In Chrome, load the extension folder from chrome://extensions, paste this token in its options, then Save and Sync now. This card updates after the first sync.</Text>
                    <Button label="Check again" onPress={refresh} />
                  </>
                ) : (
                  <Button label="Show token" variant="primary" disabled={asking} onPress={async () => {
                    try { setToken(await liveToken()) } catch { toast.show('Couldn’t reach soloyolo on your Mac. Check it’s running, then try again.') }
                  }} />
                )}
              </Stack>
            )}
          </SectionCard>
        ) : null}
        {phones && Platform.OS === 'web' && preview !== 'new' ? (
          <SectionCard title="Phone">
            <Stack pad="lg" gap="md">
              {!phones.on ? (
                <>
                  <Text variant="body" tone="secondary">Use soloyolo on your phone. Stop soloyolo on this computer and start it again with this, then come back here.</Text>
                  <Surface variant="raised" radius="lg" padded={false} style={{ padding: t.space.md, gap: t.space.xxs }}>
                    <Text variant="label" tone="tertiary">On this computer</Text>
                    <Text variant="smallStrong" selectable>python -m spike serve --phone</Text>
                  </Surface>
                  <Text variant="small" tone="tertiary">Tailscale keeps the connection private and works away from home. docs/PHONE.md has the steps.</Text>
                </>
              ) : !phones.url ? (
                <Text variant="body" tone="secondary">soloyolo couldn’t tell this computer’s address. Start it again with --url and the address your phone should use.</Text>
              ) : pcode ? (
                <>
                  <QRCode rows={pcode.qr} label="QR code to connect your phone" />
                  <Text variant="small" tone="secondary" align="center">Point your phone’s camera at it and tap the link.</Text>
                  <PairingCode code={pcode.code} steps={SCAN(pcode.url)} />
                  <Button label="New code" onPress={showCode} />
                </>
              ) : (
                <>
                  <Text variant="body" tone="secondary">
                    {`Your phone reaches this computer${phones.how === 'tailscale' ? ' over Tailscale' : phones.how === 'lan' ? ' on this Wi-Fi' : ''} at ${phones.url}.`}
                  </Text>
                  {phones.how === 'lan' ? <Text variant="small" tone="tertiary">Tailscale is safer and works away from home. docs/PHONE.md has the steps.</Text> : null}
                  {justPaired ? <Text variant="bodyStrong" tone="success">Phone connected.</Text> : null}
                  <Button label={justPaired ? 'Pair another phone' : 'Show code'} variant={justPaired ? 'secondary' : 'primary'} onPress={showCode} />
                </>
              )}
            </Stack>
            {/* the first device row draws no line of its own, and the words above aren't a row */}
            {paired ? <Divider /> : null}
            {paired ? (
              <NavList rows={phones.devices.map((d) => ({
                key: d.id, icon: 'phone-portrait-outline' as const, label: d.name,
                description: `Connected ${formatRelative(d.created)}. Last seen ${formatRelative(d.last_seen)}.`,
                value: 'Disconnect', onPress: () => setRevoking(d),
              }))} />
            ) : null}
          </SectionCard>
        ) : null}
        <ConfirmDialog open={!!revoking} title={`Disconnect ${revoking?.name ?? 'phone'}?`} destructive
                       body="It stops reaching soloyolo on this computer at once. To use it again, scan a new code."
                       confirmLabel={`Disconnect ${revoking?.name ?? 'phone'}`} onCancel={() => setRevoking(null)}
                       onConfirm={async () => {
                         const d = revoking
                         setRevoking(null)
                         if (!d) return
                         try { await revokePhone(d.id); toast.show(`${d.name} disconnected`) } catch { toast.show('Couldn’t disconnect it. Check soloyolo is running, then try again.') }
                       }} />
        {files.length ? (
          <SectionCard title="Exports in Downloads">
            <NavList rows={files.map((f) => ({
              key: f.file, lead: <NetworkIcon network={f.network} size="lg" />, label: `${NETWORK_NAMES[f.network] ?? f.network} export`,
              description: f.job?.state === 'done' ? f.job.summary ?? 'Read' : f.job?.state === 'error' ? 'Couldn’t be read. Tap to see why.' : `Saved ${formatRelative(f.modified)}`,
              value: f.job?.state === 'done' ? 'Read' : f.job && f.job.state !== 'error' ? 'Reading' : undefined,
              onPress: async () => {
                if (!f.job || f.job.state === 'error') await act('import', { file: f.file })
                router.push({ pathname: '/import', params: { file: f.file } })
              },
            }))} />
          </SectionCard>
        ) : null}
      </Screen.Body>
      <Screen.Footer>
        <Button label={done[0] ? 'Go to Today' : 'Skip for now'} variant={done[0] ? 'primary' : 'ghost'} onPress={() => router.replace('/')} />
      </Screen.Footer>
    </Screen>
  )
}
