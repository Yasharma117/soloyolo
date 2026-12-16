// Result screens, one route, the state in ?tone=.
import { StatusScreen, type StatusTone } from '@soloyolo/design-system'
import { useLocalSearchParams, useRouter } from 'expo-router'

const COPY: Record<StatusTone, { title: string; body: string; primary?: string }> = {
  success: { title: 'Chats imported', body: '312 LinkedIn messages read and 4 promises found. They’re on Today when they matter.', primary: 'Go to Today' },
  error: { title: 'Import failed', body: 'Couldn’t read this file. Export it again as JSON, then try once more.', primary: 'Try again' },
  pending: { title: 'Reading your chats', body: 'This takes a minute or two. You can leave this screen.' },
  info: { title: 'Telegram not paired', body: 'Pair it to get today’s promises every morning at 07:30.', primary: 'Pair Telegram' },
}

export default function Status() {
  const router = useRouter()
  const { tone: asked } = useLocalSearchParams<{ tone?: string }>()
  const tone: StatusTone = asked && asked in COPY ? (asked as StatusTone) : 'success' // an unknown ?tone= shows success, not a broken mark
  const c = COPY[tone]
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'))
  // each primary does what it says: Go to Today opens Today, Pair Telegram opens Set up, Try again goes back to try
  const go: Record<StatusTone, () => void> = { success: () => router.replace('/'), info: () => router.push('/welcome'), error: back, pending: back }
  return <StatusScreen tone={tone} title={c.title} body={c.body} primary={c.primary ? { label: c.primary, onPress: go[tone] } : undefined} secondary={{ label: 'Close', onPress: back }} />
}
