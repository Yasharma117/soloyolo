// Your private note on a person, on their About tab. Saved a moment after you stop typing, and when you leave.
// It stays on the Mac (spike/store.py note table) and nothing that builds a model's input reads it.
import { SectionCard, Stack, TextField, useToast } from '@soloyolo/design-system'
import { useEffect, useRef, useState } from 'react'
import { saveNote, useData } from './api'
import type { Note } from './types'

const WAIT = 800 // ms after the last keystroke
const MAX = 2000 // the server's limit (Store.NOTE_MAX)
// Typed but not saved yet, by person. Leaving the tab saves on the way out, and coming straight back can load the
// note before that save lands: the field shows these words, not the older copy, and keeps them to save again.
const unsaved = new Map<number, string>()

export function PersonNote({ personId, first }: { personId: number; first: string }) {
  const toast = useToast()
  const note = useData<Note>(`/api/note/${personId}`)
  const [text, setText] = useState<string | null>(null) // null until loaded; after that, yours
  const pending = useRef<string | null>(unsaved.get(personId) ?? null)
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  if (text === null && note.data) setText(unsaved.get(personId) ?? note.data.text)
  const flush = () => {
    clearTimeout(timer.current)
    const value = pending.current
    if (value === null) return
    pending.current = null
    unsaved.set(personId, value)
    saveNote(personId, value)
      .then(() => { if (unsaved.get(personId) === value) unsaved.delete(personId) })
      .catch(() => toast.show('Couldn’t save your note. Check soloyolo is running on your Mac, then try again.'))
  }
  const flushRef = useRef(flush)
  useEffect(() => { flushRef.current = flush })
  useEffect(() => () => flushRef.current(), []) // leaving the screen saves what's typed
  // an older soloyolo has no notes: no field to lose words in. Once the field is up, a failed reload keeps it.
  if (text === null) return null
  return (
    <SectionCard title="Your note">
      <Stack pad="lg">
        <TextField label="Note" bare multiline maxLength={MAX} value={text} placeholder={`Something to remember about ${first}`}
                   hint="Only you see this. It stays on your Mac and is never sent to Claude or any AI."
                   onChangeText={(v) => {
                     setText(v)
                     pending.current = v
                     clearTimeout(timer.current)
                     timer.current = setTimeout(flush, WAIT)
                   }} />
      </Stack>
    </SectionCard>
  )
}
