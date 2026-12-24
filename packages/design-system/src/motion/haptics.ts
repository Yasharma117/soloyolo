// One buzz per gesture, at the moment it means something (Telegram's rule). expo-haptics has no intensity, so the
// map is by kind. Silent on the web, and a failed buzz is never an error.
import * as Haptics from 'expo-haptics'
import { Platform } from 'react-native'

const on = Platform.OS !== 'web'
const quiet = (p: Promise<unknown>) => { p.catch(() => {}) }

export const haptic = {
  /** A hold opened a menu. */
  hold: () => { if (on) quiet(Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium)) },
  /** A swipe crossed its commit line, or the finger slid onto another row of a menu. */
  tick: () => { if (on) quiet(Haptics.selectionAsync()) },
  /** Done, and only Done: when the flying avatar lands on its Undo. */
  success: () => { if (on) quiet(Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success)) },
  /** An action failed (with a 4 pt shake on what failed). */
  error: () => { if (on) quiet(Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error)) },
}
