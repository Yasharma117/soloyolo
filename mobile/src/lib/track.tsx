// Track this: hold a message in a person's Timeline to add a promise the reader missed. The menu asks whose promise
// it is, a sheet lets you say it short (it starts as the message), and the item joins the Promises tab. A re-read on
// the Mac keeps it (spike/store.py replace_extraction).
import { ActionMenu, BottomSheet, Button, TextField, TimelineEvent, useTheme, useToast, type MenuAction, type MenuAnchor } from '@soloyolo/design-system'
import { useState } from 'react'
import { AlreadyTracked, track } from './api'
import type { Item, Message, Owner } from './types'

const FAILED = 'Couldn’t save that. Check soloyolo is running on your Mac, then try again.'
const MAX = 200

/** The message as one line, at most 200 characters (the server's limit). */
const oneLine = (text: string) => text.replace(/\s+/g, ' ').trim().slice(0, MAX)
/** A first draft of the action: the message, without a leading "I'll" or "Will", so it reads after "You said you'd". */
const draftOf = (text: string) => {
  const s = oneLine(text).replace(/^(i\s*['’]?\s*ll|i will|will)\s+/i, '')
  return s.charAt(0).toUpperCase() + s.slice(1)
}

/** What the Timeline needs to offer Track: the person, their items (to skip what's tracked) and the items' sources. */
export type TrackOn = { person: { id: number; name: string }; items: Item[]; sources: Set<number> }

/** Called before the screen knows the person (hooks can't wait for the data); `hold` and `ui` take it once it does. */
export function useTrack() {
  const toast = useToast()
  const t = useTheme()
  const [held, setHeld] = useState<{ m: Message; at?: MenuAnchor } | null>(null)
  const [draft, setDraft] = useState<{ m: Message; owner: Owner; action: string } | null>(null)
  const [saving, setSaving] = useState(false)
  const tracked = (on: TrackOn, m: Message, owner: Owner) => on.items.some((c) => c.source_message_id === m.id && c.owner === owner)
  /** For TimelineEvent's onLongPress: nothing for a call, or a message already tracked both ways. */
  const hold = (on: TrackOn, m: Message) => (m.text === '[call]' || (tracked(on, m, 'me') && tracked(on, m, 'them'))
    ? undefined : (at?: MenuAnchor) => setHeld({ m, at }))
  // the menu's layer goes first: a sheet opened in the same frame as the menu closes can fail to show on iOS
  const pick = (m: Message, owner: Owner) => { setTimeout(() => setDraft({ m, owner, action: draftOf(m.text) }), t.motion.base) }
  // the likelier one first: what you wrote is more often your promise, what they wrote theirs
  const actions = (on: TrackOn, first: string, m: Message): MenuAction[] => {
    const mine: MenuAction = { label: 'Track my promise', icon: 'arrow-up', onPress: () => pick(m, 'me') }
    const theirs: MenuAction = { label: `Track ${first}’s promise`, icon: 'arrow-down', onPress: () => pick(m, 'them') }
    return (m.from_me ? [mine, theirs] : [theirs, mine]).filter((a) => !tracked(on, m, a === mine ? 'me' : 'them'))
  }
  const save = async (person: TrackOn['person']) => {
    if (!draft || saving) return
    setSaving(true)
    try {
      await track(person.id, draft.m.id, draft.owner, draft.action)
      setDraft(null)
      toast.show('Tracking it')
    } catch (e) {
      if (e instanceof AlreadyTracked) setDraft(null)
      toast.show(e instanceof AlreadyTracked ? 'Already tracking that' : FAILED)
    } finally {
      setSaving(false)
    }
  }
  const ui = (on: TrackOn) => {
    const first = on.person.name.split(' ')[0]!
    return (
    <>
      <ActionMenu open={!!held} onClose={() => setHeld(null)} anchor={held?.at}
                  preview={held ? <TimelineEvent who={first} text={held.m.text} ts={held.m.ts} fromMe={!!held.m.from_me} isSource={on.sources.has(held.m.id)} last /> : null}
                  groups={held ? [actions(on, first, held.m)] : []} />
      <BottomSheet open={!!draft} onClose={() => setDraft(null)}
                   title={draft?.owner === 'me' ? `Your promise to ${first}` : `${first}’s promise`} subtitle={draft ? `“${oneLine(draft.m.text)}”` : undefined}
                   footer={<Button label="Track it" variant="primary" loading={saving} disabled={!draft?.action.trim()} onPress={() => save(on.person)} />}>
        {draft ? (
          <TextField label={draft.owner === 'me' ? 'What you’ll do' : `What ${first} will do`} multiline maxLength={MAX}
                     value={draft.action} onChangeText={(action) => setDraft({ ...draft, action })}
                     hint="Say it short, like “Send the NOC by Friday”." />
        ) : null}
      </BottomSheet>
    </>
    )
  }
  return { hold, ui }
}
