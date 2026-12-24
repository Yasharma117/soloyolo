import { Button, LaunchWink, Text, ThemeProvider as DSTheme, ToastProvider, motion, useDesignFonts, useTheme } from '@soloyolo/design-system'
import { DarkTheme, DefaultTheme, Stack, ThemeProvider, type ErrorBoundaryProps } from 'expo-router'
import * as SplashScreen from 'expo-splash-screen'
import { StatusBar } from 'expo-status-bar'
import { Platform, ScrollView } from 'react-native'
import { GestureHandlerRootView } from 'react-native-gesture-handler'
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context'
import { AppearanceProvider } from '../lib/appearance'
import { DeviceFrame } from '../lib/device-frame'
import { ReasonProvider } from '../lib/reasons'

// The native launch screen (the Wink mark on paper, app.json) stays up until the app first draws, which is after the
// fonts load. That first frame is LaunchWink: the same mark in the same place, so the hand-over can't be seen. It then
// winks once and fades into the first screen. Android fades the native screen out; keep that short.
SplashScreen.setOptions({ duration: motion.splashFade, fade: true })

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
              {Platform.OS === 'web' ? null : <LaunchWink />}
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
