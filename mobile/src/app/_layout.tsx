import { Button, Text, ThemeProvider as DSTheme, ToastProvider, useDesignFonts, useTheme, useToast } from '@soloyolo/design-system'
import { DarkTheme, DefaultTheme, router, Stack, ThemeProvider, type ErrorBoundaryProps } from 'expo-router'
import { StatusBar } from 'expo-status-bar'
import { useEffect } from 'react'
import { ScrollView } from 'react-native'
import { sourceSettled, useSource } from '../lib/api'
import { GestureHandlerRootView } from 'react-native-gesture-handler'
import { AppearanceProvider } from '../lib/appearance'
import { DeviceFrame } from '../lib/device-frame'
import { ReasonProvider } from '../lib/reasons'

// The app opened on the demo and has just found your Mac: close whatever was open over the tabs, say so, and only
// then let saves through (api.ts), so nothing asked for on the demo lands on the real data.
function Handoff({ source }: { source: number }) {
  const toast = useToast()
  useEffect(() => {
    sourceSettled(source)
    if (source === 0) return
    if (router.canDismiss()) router.dismissAll()
    toast.show('Connected to your Mac')
  }, [source]) // eslint-disable-line react-hooks/exhaustive-deps
  return null
}

function Navigation() {
  const t = useTheme()
  const source = useSource()
  const base = t.scheme === 'dark' ? DarkTheme : DefaultTheme
  return (
    <ThemeProvider value={{ ...base, colors: { ...base.colors, background: t.color.background, card: t.color.background, primary: t.color.accent, text: t.color.textPrimary } }}>
      {/* a new key draws every screen, sheet and toast again from scratch when the app finds the Mac after the demo */}
      <ToastProvider key={source}>
        <ReasonProvider>
          <Handoff source={source} />
          <Stack screenOptions={{ headerShown: false }}>
            <Stack.Screen name="(tabs)" />
            <Stack.Screen name="person/[id]" options={{ presentation: 'modal' }} />
            <Stack.Screen name="design" options={{ presentation: 'modal' }} />
            <Stack.Screen name="screens" options={{ presentation: 'modal' }} />
            <Stack.Screen name="status" />
            <Stack.Screen name="welcome" />
            <Stack.Screen name="pair" />
            <Stack.Screen name="import" />
            <Stack.Screen name="merges" />
            <Stack.Screen name="week" />
          </Stack>
        </ReasonProvider>
      </ToastProvider>
      <StatusBar style={t.scheme === 'dark' ? 'light' : 'dark'} />
    </ThemeProvider>
  )
}

export default function Root() {
  if (!useDesignFonts()) return null // a moment at launch, so headlines never flash in a fallback face
  return (
    <AppearanceProvider>
      {(scheme) => (
        <DSTheme scheme={scheme}>
          <DeviceFrame>
            <GestureHandlerRootView style={{ flex: 1 }}>
              <Navigation />
            </GestureHandlerRootView>
          </DeviceFrame>
        </DSTheme>
      )}
    </AppearanceProvider>
  )
}

// If anything throws while rendering, show it instead of a blank screen, with a way to retry.
export function ErrorBoundary({ error, retry }: ErrorBoundaryProps) {
  return (
    <ScrollView contentContainerStyle={{ padding: 24, paddingTop: 80, gap: 12 }}>
      <Text variant="heading">soloyolo hit an error</Text>
      <Text variant="small" selectable>{error.message}</Text>
      <Text variant="caption" tone="tertiary" selectable>{(error.stack ?? '').slice(0, 1500)}</Text>
      <Button label="Try again" variant="primary" onPress={retry} />
    </ScrollView>
  )
}
