// After "Not needed", one optional question: why? The mark is saved first, so skipping costs nothing.
// The answers are Run 6's buckets (spike/eval/RESULTS.md), counted from real use instead of a one-off scoring.
import { ConfirmDialog, ReasonSheet, type Reason } from '@soloyolo/design-system'
import { createContext, useCallback, useContext, useState, type ReactNode } from 'react'
import type { Item } from './types'

export type ReasonKey = 'off_chat' | 'not_needed' | 'let_go' | 'misread'

export const REASONS: Reason<ReasonKey>[] = [
  { key: 'off_chat', label: 'Done, but not on the chat', icon: 'checkmark-circle-outline' },
  { key: 'not_needed', label: 'No longer needed', icon: 'remove-circle-outline' },
  { key: 'let_go', label: 'Letting it go', icon: 'hand-left-outline' },
  { key: 'misread', label: 'Never a real promise', icon: 'alert-circle-outline' },
]

type Ask = (item: Item) => Promise<ReasonKey | null>
const Ctx = createContext<Ask>(async () => null)

// Snoozing something you've snoozed before: one calm question, asked once per snooze, never a lock. A tap outside
// keeps it on, since a snooze is what was asked for. There's no third question about why: the answer here is enough.
type StillOn = (item: Item) => Promise<'still_on' | 'let_go'>
const StillOnCtx = createContext<StillOn>(async () => 'still_on')

export function ReasonProvider({ children }: { children: ReactNode }) {
  const [pending, setPending] = useState<{ item: Item; done: (k: ReasonKey | null) => void } | null>(null)
  const ask = useCallback<Ask>((item) => new Promise((done) => setPending({ item, done })), [])
  const finish = (k: ReasonKey | null) => {
    pending?.done(k)
    setPending(null)
  }
  const [again, setAgain] = useState<{ item: Item; done: (k: 'still_on' | 'let_go') => void } | null>(null)
  const askStillOn = useCallback<StillOn>((item) => new Promise((done) => setAgain({ item, done })), [])
  const answer = (k: 'still_on' | 'let_go') => {
    again?.done(k)
    setAgain(null)
  }
  return (
    <Ctx.Provider value={ask}>
      <StillOnCtx.Provider value={askStillOn}>
        {children}
        <ReasonSheet open={!!pending} title="Why isn’t it needed?" subtitle={pending?.item.action}
                     reasons={REASONS} onPick={finish} onSkip={() => finish(null)} />
        <ConfirmDialog open={!!again} title="Still on, or let it go?"
                       body={again ? `You’ve snoozed “${again.item.action}” before. Still on snoozes it again. Let it go marks it not needed.` : ''}
                       cancelLabel="Still on" confirmLabel="Let it go"
                       onCancel={() => answer('still_on')} onConfirm={() => answer('let_go')} />
      </StillOnCtx.Provider>
    </Ctx.Provider>
  )
}

export const useAskWhy = () => useContext(Ctx)
export const useAskStillOn = () => useContext(StillOnCtx)
