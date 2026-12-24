import { Button, LaunchWink, Text, ThemeProvider as DSTheme, ToastProvider, useDesignFonts, useTheme } from '@soloyolo/design-system'
import { DarkTheme, DefaultTheme, Stack, ThemeProvider, type ErrorBoundaryProps } from 'expo-router'
import * as SplashScreen from 'expo-splash-screen'
import { StatusBar } from 'expo-status-bar'
import { Platform, ScrollView } from 'react-native'
import { GestureHandlerRootView } from 'react-native-gesture-handler'
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context'
import { AppearanceProvider } from '../lib/appearance'
import { DeviceFrame } from '../lib/device-frame'
import { ReasonProvider } from '../lib/reasons'

// Keep the native launch screen (the Wink mark on paper, app.json) up while the fonts load, then hand over to the
// same mark drawn by the app, which winks once and fades into the first screen. If anything stalls, never strand it.
const T0 = Date.now()
const mark = (m: string) => console.log(`[wink-clip] ${m} +${Date.now() - T0}ms`) // clips branch only
void SplashScreen.preventAutoHideAsync().then((r) => mark(`prevent ${String(r)}`)).catch((e) => mark(`prevent failed ${String(e)}`))
const hideSplash = () => { mark('hide called'); void SplashScreen.hideAsync().then(() => mark('hide done')).catch((e) => mark(`hide failed ${String(e)}`)) }
setTimeout(() => { mark('fallback'); hideSplash() }, 6000)

function Navigation() {
  const t = useTheme()
  const base = t.scheme === 'dark' ? DarkTheme : DefaultTheme
  return (
    <ThemeProvider value={{ ...base, colors: { ...base.colors, background: t.color.background, card: t.color.background, primary: t.color.accent, text: t.color.textPrimary } }}>
      <ToastProvider>
        <ReasonProvider>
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
              {Platform.OS === 'web' ? null : <LaunchWink onShown={hideSplash} />}
            </GestureHandlerRootView>
          </DeviceFrame>
        </DSTheme>
      )}
    </AppearanceProvider>
  )
}

// If anything throws while rendering, show it instead of a blank screen, with a way to retry. It replaces the
// whole root, providers included, so it brings its own safe area and reads the device's theme.
export function ErrorBoundary({ error, retry }: ErrorBoundaryProps) {
  const t = useTheme()
  return (
    <SafeAreaProvider>
      <SafeAreaView style={{ flex: 1, backgroundColor: t.color.background }}>
        <ScrollView contentContainerStyle={{ padding: t.space.xxl, gap: t.space.md }}>
          <Text variant="heading">soloyolo hit an error</Text>
          <Text variant="small" selectable>{error.message}</Text>
          <Text variant="caption" tone="tertiary" selectable>{(error.stack ?? '').slice(0, 1500)}</Text>
          <Button label="Try again" variant="primary" onPress={retry} />
        </ScrollView>
      </SafeAreaView>
    </SafeAreaProvider>
  )
}
