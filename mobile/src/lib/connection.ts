// Which soloyolo this phone talks to: the address and device token it got by pairing (docs/PHONE.md).
// The address and "you chose the demo" are in AsyncStorage; the token is in the Keychain / Keystore (expo-secure-store).
// Not used on the web, where the app is served by soloyolo itself.
import AsyncStorage from '@react-native-async-storage/async-storage'
import * as SecureStore from 'expo-secure-store'
import { Platform } from 'react-native'

const URL_KEY = 'soloyolo.server.url'
const TOKEN_KEY = 'soloyolo.server.token'
const DEMO_KEY = 'soloyolo.demo'

export type Saved = { url: string; token: string }

const native = Platform.OS !== 'web'

export async function load(): Promise<{ saved: Saved | null; demo: boolean }> {
  if (!native) return { saved: null, demo: false }
  try {
    const [url, demo] = await Promise.all([AsyncStorage.getItem(URL_KEY), AsyncStorage.getItem(DEMO_KEY)])
    const token = url ? await SecureStore.getItemAsync(TOKEN_KEY) : null
    return { saved: url && token ? { url, token } : null, demo: demo === '1' }
  } catch {
    return { saved: null, demo: false }
  }
}

export async function save(s: Saved): Promise<void> {
  await SecureStore.setItemAsync(TOKEN_KEY, s.token)
  await AsyncStorage.multiSet([[URL_KEY, s.url], [DEMO_KEY, '0']])
}

export async function forget(): Promise<void> {
  await Promise.all([SecureStore.deleteItemAsync(TOKEN_KEY), AsyncStorage.removeItem(URL_KEY)])
}

export async function chooseDemo(): Promise<void> {
  if (native) await AsyncStorage.setItem(DEMO_KEY, '1')
}

/** What someone types or scans: "100.1.2.3" (port 8765 assumed), "https://mac.tail1234.ts.net", "http://192.168.1.5:8765/".
 *  Only scheme, host and port are kept. (A regex, not URL: React Native's URL is partial.) */
export function normalizeUrl(input: string): string | null {
  const m = /^(?:(https?):\/\/)?([a-z0-9.-]+|\[[0-9a-f:]+\])(?::(\d{1,5}))?\/?$/i.exec(input.trim())
  if (!m) return null
  const [, scheme, host, port] = m
  return `${(scheme ?? 'http').toLowerCase()}://${host!.toLowerCase()}${port ? `:${port}` : scheme ? '' : ':8765'}`
}
