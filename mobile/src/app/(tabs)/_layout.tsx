import { FloatingTabBar, type TabItem } from '@soloyolo/design-system'
import { useRouter } from 'expo-router'
import { Tabs } from 'expo-router/js-tabs'
import { useEffect, useRef } from 'react'
import { Platform } from 'react-native'
import { useConnection, useData, useMode } from '../../lib/api'
import type { TodaySummary } from '../../lib/types'

export default function TabsLayout() {
  const today = useData<TodaySummary>('/api/today')
  const router = useRouter()
  const conn = useConnection()
  const mode = useMode()
  // On a phone with no soloyolo to talk to (never paired, or the server forgot it), open Connect once per launch,
  // unless you chose the demo. The web app is served by soloyolo itself, so it never asks.
  const asked = useRef(false)
  useEffect(() => {
    if (Platform.OS === 'web' || asked.current || !conn.loaded || mode === 'checking') return
    if (conn.lost || (!conn.paired && !conn.demoChosen && mode === 'demo')) {
      asked.current = true
      router.push('/pair')
    }
  }, [conn, mode, router])
  const items: TabItem[] = [
    { key: 'index', label: 'Today', icon: 'sunny-outline', iconActive: 'sunny', dot: !!today.data?.today.length },
    { key: 'people', label: 'People', icon: 'people-outline', iconActive: 'people' },
    { key: 'all', label: 'All open', icon: 'albums-outline', iconActive: 'albums' },
    { key: 'sources', label: 'Sources', icon: 'git-network-outline', iconActive: 'git-network' },
  ]
  return (
    <Tabs screenOptions={{ headerShown: false }}
          tabBar={({ state, navigateToTab }) => (
            <FloatingTabBar items={items} active={state.routes[state.index]!.name}
                            onSelect={(name) => { const r = state.routes.find((x) => x.name === name); if (r) navigateToTab(r.key) }} />
          )}>
      <Tabs.Screen name="index" options={{ title: 'Today' }} />
      <Tabs.Screen name="people" options={{ title: 'People' }} />
      <Tabs.Screen name="all" options={{ title: 'All open' }} />
      <Tabs.Screen name="sources" options={{ title: 'Sources' }} />
    </Tabs>
  )
}
