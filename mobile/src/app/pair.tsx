// Connect this phone to your own soloyolo (docs/PHONE.md). Three ways in:
//   - scanning the QR code on your computer opens soloyolo://pair?url=...&code=..., which lands here and connects at once
//   - the app opens here on first launch when it has no server
//   - typing the address and code by hand, or a cloud server's address and an invite code (docs/DEPLOY.md);
//     a cloud server shows its consent text first, and connects once you agree
// Already connected, it says where, and can disconnect.
import { Button, InlineError, Loader, NavList, Row, Screen, SectionCard, Stack, Text, TextField, useTheme, useToast } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { useEffect, useRef, useState } from 'react'
import { View } from 'react-native'
import { chooseDemo, CLOUD_URL, type Consent, ConsentNeeded, demoIfUndecided, disconnect, pair, useConnection, useMode } from '../lib/api'
import { normalizeUrl } from '../lib/connection'

/** The consent file is short markdown: show it as plain lines. */
const plain = (md: string) => md.replace(/\*\*|__/g, '').replace(/^#+\s*/gm, '').trim()

const STEPS = [
  'On your computer, start soloyolo with: python -m spike serve --phone',
  'It shows a QR code in the terminal, and on the Set up screen under Phone.',
  'Point this phone’s camera at it and tap the link.',
]

export default function Pair() {
  const t = useTheme()
  const router = useRouter()
  const toast = useToast()
  const conn = useConnection()
  const mode = useMode()
  const params = useLocalSearchParams<{ url?: string; code?: string }>()
  const [url, setUrl] = useState(params.url ?? CLOUD_URL ?? '')
  const [code, setCode] = useState(params.code ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [urlError, setUrlError] = useState<string | undefined>()
  const [consent, setConsent] = useState<Consent | null>(null)

  const connect = async (rawUrl: string, rawCode: string, agreed?: string) => {
    const target = normalizeUrl(rawUrl)
    if (!target) return setUrlError('Type the address your computer shows, like 100.101.102.103:8765.')
    setUrlError(undefined)
    setError(null)
    setBusy(true)
    try {
      await pair(target, rawCode.trim(), agreed)
      setConsent(null)
      toast.show('Phone connected')
      router.replace('/')
    } catch (e) {
      if (e instanceof ConsentNeeded) return setConsent(e.consent)
      setConsent(null)
      setError(e instanceof Error && e.message ? e.message : 'That didn’t work. Show a new code on your computer and try again.')
    } finally {
      setBusy(false)
    }
  }

  // Opened from the QR code: connect straight away, once.
  const tried = useRef(false)
  useEffect(() => {
    if (tried.current || !params.url || !params.code) return
    tried.current = true
    void connect(params.url, params.code)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.url, params.code])

  // First launch, nothing chosen yet: this screen is a choice (connect, or try the demo), so there's no back button.
  // Otherwise back is always shown, so it never pops in a moment after the screen opens and shifts every field down.
  const gate = !conn.paired && !conn.demoChosen
  const back = gate ? undefined : () => (router.canGoBack() ? router.back() : router.replace('/'))
  // Leaving the first-launch screen any other way (Android's back) means "not now": that's the demo, so remember it,
  // or every link to an unknown page (which opens Today) brings Connect back.
  useEffect(() => () => { void demoIfUndecided() }, [])
  // Until the saved connection is read (a few milliseconds), we can't tell first launch from a returning visit,
  // so draw nothing rather than a header whose back button would appear a moment later.
  if (!conn.loaded) return <View style={{ flex: 1, backgroundColor: t.color.background }} />
  return (
    <Screen>
      <Screen.Header title="Connect to soloyolo" subtitle="Pair this phone with soloyolo on your own computer." onBack={back} />
      <Screen.Body>
        {conn.lost ? (
          <InlineError title="This phone was disconnected." body="soloyolo on your computer no longer knows it. Scan a new code to connect again." />
        ) : null}
        {conn.paired && !conn.lost ? (
          <SectionCard title="Connected">
            <NavList rows={[{ icon: 'desktop-outline', label: conn.url, description: mode === 'live' ? 'Reachable now' : 'Not reachable right now. Is your computer on, and this phone on Tailscale?' }]} />
          </SectionCard>
        ) : null}
        {busy && params.url ? (
          <View style={{ paddingHorizontal: t.layout.gutter }}><Loader label={`Connecting to ${normalizeUrl(params.url) ?? params.url}...`} /></View>
        ) : null}
        {consent ? (
          <SectionCard title="Before you join">
            <Stack pad="lg" gap="md">
              <Text variant="small" tone="secondary">{plain(consent.text)}</Text>
              <Button label="Agree and connect" variant="primary" loading={busy} onPress={() => connect(url, code, consent.version)} />
              <Button label="Not now" variant="ghost" disabled={busy} onPress={() => setConsent(null)} />
            </Stack>
          </SectionCard>
        ) : null}
        <SectionCard title="Scan the code">
          <Stack pad="lg" gap="xs">
            {STEPS.map((s, i) => (
              <Row key={s} gap="sm" align="flex-start">
                <Text variant="smallStrong" tone="tertiary" style={{ width: t.space.lg }}>{i + 1}</Text>
                <Text variant="small" tone="secondary" style={{ flex: 1 }}>{s}</Text>
              </Row>
            ))}
          </Stack>
        </SectionCard>
        <SectionCard title="Or type it">
          <Stack pad="lg" gap="md">
            <TextField label="Address" value={url} onChangeText={setUrl} placeholder="100.101.102.103:8765" keyboardType="url"
                       autoCapitalize="none" autoComplete="off" error={urlError} hint="Shown under the QR code on your computer. For a hosted soloyolo, its https:// address." />
            <TextField label="Code" value={code} onChangeText={setCode} placeholder="ABCD-EFGH" autoCapitalize="characters" autoComplete="off"
                       hint="Works once: 10 minutes from your computer, 7 days for an invite." />
            {error ? <View style={{ marginHorizontal: -t.space.lg }}><InlineError title="Couldn’t connect." body={error} /></View> : null}
            <Button label={busy ? 'Connecting...' : 'Connect'} variant="primary" loading={busy} disabled={!url.trim() || code.replace(/[^a-z0-9]/gi, '').length < 8}
                    onPress={() => connect(url, code)} />
          </Stack>
        </SectionCard>
      </Screen.Body>
      <Screen.Footer>
        {conn.paired ? (
          <Button label="Disconnect phone" variant="danger" onPress={async () => { await disconnect(); toast.show('Phone disconnected') }} />
        ) : (
          <Button label="Try the demo" variant="ghost" onPress={async () => { await chooseDemo(); router.replace('/') }} />
        )}
      </Screen.Footer>
    </Screen>
  )
}
