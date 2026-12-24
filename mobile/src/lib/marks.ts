// What a swipe or tap does to an item: save the mark, say so, offer Undo. And how a list moves when a marked item
// leaves it: the rows under it close the gap.
import { ease, useTheme, useToast } from '@soloyolo/design-system'
import { FadeOut, LinearTransition, ReduceMotion, useReducedMotion } from 'react-native-reanimated'
import { mark, useData } from './api'
import { useAskWhy, type ReasonKey } from './reasons'
import { keyOf, type Item, type Mark, type Week } from './types'

const SAID: Record<Mark, string> = {
  done: 'Kept', dismissed: 'Marked not needed', open: 'Kept on for 3 more days', snoozed: 'Snoozed for 3 days', clear: 'Undone',
}
const SAID_WHY: Record<ReasonKey, string> = {
  off_chat: 'Marked done', not_needed: 'Marked not needed', let_go: 'Let go', misread: 'Marked not a promise',
}
const FAILED = 'Couldn’t save that. Check soloyolo is running on your Mac, then try again.'

export function useMarks() {
  const toast = useToast()
  const askWhy = useAskWhy()
  // Done is the moment soloyolo rewards: its toast counts the promises kept in the last seven days, this one
  // included, and rolls that count up by one. Read before the mark, so a refresh mid-way can't count it twice.
  const week = useData<Week>('/api/week').data
  const keptBefore = (item: Item) => (week ? week.done.filter((x) => keyOf(x) !== keyOf(item)).length : null)
  const act = async (item: Item, state: Mark) => {
    const before = state === 'done' ? keptBefore(item) : null
    try {
      await mark(item, state)
      const said = state === 'done' && item.owner !== 'me' ? 'Done' : SAID[state] // theirs, kept: done, not "Kept" by you
      toast.show(said, state === 'clear' ? undefined : () => mark(item, 'clear'), before !== null ? { kept: before + 1 } : undefined)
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
  const snooze = async (item: Item, days: number) => {
    try {
      await mark(item, 'snoozed', undefined, days)
      toast.show(days === 1 ? 'Snoozed until tomorrow' : `Snoozed for ${days} days`, () => mark(item, 'clear'))
    } catch {
      toast.show(FAILED)
    }
  }
  return {
    done: (i: Item) => act(i, 'done'),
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
