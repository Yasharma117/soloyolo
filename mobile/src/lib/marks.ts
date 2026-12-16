// What a swipe or tap does to an item: save the mark, say so, offer Undo. And how a list moves when a marked item
// leaves it: the rows under it close the gap.
import { ease, useTheme, useToast, type FlyFrom } from '@soloyolo/design-system'
import { FadeOut, LinearTransition, ReduceMotion, useReducedMotion } from 'react-native-reanimated'
import { mark } from './api'
import { useAskStillOn, useAskWhy, type ReasonKey } from './reasons'
import type { Item, Mark } from './types'

const SAID: Record<Mark, string> = {
  done: 'Marked done', dismissed: 'Marked not needed', open: 'Kept on for 3 more days', snoozed: 'Snoozed for 3 days', clear: 'Undone',
}
const SAID_WHY: Record<ReasonKey, string> = {
  off_chat: 'Marked done', not_needed: 'Marked not needed', let_go: 'Let go', misread: 'Marked not a promise',
}
const FAILED = 'Couldn’t save that. Check soloyolo is running on your Mac, then try again.'

export function useMarks() {
  const toast = useToast()
  const askWhy = useAskWhy()
  const askStillOn = useAskStillOn()
  const t = useTheme()
  // `from`: where the person's avatar was when Done was picked, so it flies into the toast's Undo. Only Done flies.
  const act = async (item: Item, state: Mark, from?: FlyFrom) => {
    try {
      await mark(item, state)
      toast.show(SAID[state], state === 'clear' ? undefined : () => mark(item, 'clear'), state === 'done' && from ? { from } : undefined)
    } catch {
      toast.show(FAILED)
    }
  }
  // Saved before the question, so a skipped sheet, a closed app or a lost connection still leaves the mark.
  const dismiss = async (item: Item) => {
    try {
      await mark(item, 'dismissed')
    } catch {
      return toast.show(FAILED)
    }
    const why = await askWhy(item)
    try {
      if (why) await mark(item, 'dismissed', why)
      toast.show(why ? SAID_WHY[why] : SAID.dismissed, () => mark(item, 'clear'))
    } catch {
      toast.show(FAILED)
    }
  }
  // A second snooze asks once: still on (snooze as asked), or let it go (not needed, why already said).
  // The question waits for the layer the snooze came from (Today's menu, the person page's sheet) to go first: a
  // dialog opened while another layer is still up or leaving can fail to show on iOS, and the snooze would never land.
  const snooze = async (item: Item, days: number) => {
    const again = (item.snooze_count ?? 0) >= 1
    if (again) await new Promise((go) => setTimeout(go, t.motion.slow))
    if (again && (await askStillOn(item)) === 'let_go') {
      try {
        await mark(item, 'dismissed', 'let_go')
        return toast.show(SAID_WHY.let_go, () => mark(item, 'clear'))
      } catch {
        return toast.show(FAILED)
      }
    }
    try {
      await mark(item, 'snoozed', undefined, days)
      toast.show(days === 1 ? 'Snoozed until tomorrow' : `Snoozed for ${days} days`, () => mark(item, 'clear'))
    } catch {
      toast.show(FAILED)
    }
  }
  return {
    done: (i: Item, from?: FlyFrom) => act(i, 'done', from),
    snooze,
    dismiss,
    keep: (i: Item) => act(i, 'open'),
    undo: (i: Item) => act(i, i.status === 'done' && i.resolved_by && i.resolved_by !== 'you' ? 'open' : 'clear'),
  }
}

/**
 * For each row of a list a mark can change: spread on an Animated.View around the row, and around whatever sits
 * below the rows. When a row leaves, the ones under it slide up over `motion.move` on `curve.move` (Telegram's list
 * closing a gap) and the leaving one fades out over `motion.base`. Nothing enters from transparent: a row that
 * arrives (Undo) is simply there, since on an Android with animations off a layout animation can stop at its first
 * frame. With reduced motion (which that Android reports) nothing animates; the list just changes.
 */
export function useGapMotion() {
  const t = useTheme()
  const reduced = useReducedMotion()
  if (reduced) return {}
  return {
    layout: LinearTransition.duration(t.motion.move).easing(ease.move).reduceMotion(ReduceMotion.System),
    exiting: FadeOut.duration(t.motion.base).easing(ease.exit).reduceMotion(ReduceMotion.System),
  }
}
