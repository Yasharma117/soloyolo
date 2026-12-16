import { useState } from 'react'
import { View } from 'react-native'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { TextField } from '../components/TextField/TextField'
import { Press } from '../motion'
import { useTheme } from '../theme'

/** The kept words plus one typed but not kept yet: what a confirm button should save. */
export function withDraft(words: string[], draft: string, max = 10): string[] {
  const next = [...words]
  for (const part of draft.split(',')) {
    const w = part.trim().replace(/\s+/g, ' ')
    if (w && next.length < max && !next.some((x) => x.toLocaleLowerCase() === w.toLocaleLowerCase())) next.push(w)
  }
  return next
}

/**
 * A few words, typed and kept as chips: "Still catch these words" when muting a chat. Type one and press return
 * (or a comma) to keep it; tap a kept word to take it off; tap a suggestion to add it. Kept words are filled, offered
 * ones outlined; neither is marigold, which is for what's urgent.
 */
export function KeywordField({ label, hint, words, onChange, onDraft, suggestions = [], max = 10, placeholder }: {
  label: string; hint?: string; words: string[]; onChange: (words: string[]) => void
  /** The word typed but not kept yet, so a confirm button can keep it too (use `withDraft`). */
  onDraft?: (draft: string) => void
  /** Offered under the field until picked: "₹", "rent". */
  suggestions?: string[]; max?: number; placeholder?: string
}) {
  const t = useTheme()
  const [draft, setDraftState] = useState('')
  const setDraft = (v: string) => { setDraftState(v); onDraft?.(v) }
  const has = (w: string) => words.some((x) => x.toLocaleLowerCase() === w.toLocaleLowerCase())
  const keep = (typed: string) => {
    const next = withDraft(words, typed, max)
    if (next.length !== words.length) onChange(next)
    setDraft('')
  }
  // a chip is 24 tall; the slop takes its target to 48, past size.touch
  const slop = { top: t.space.md, bottom: t.space.md, left: t.space.xs, right: t.space.xs }
  const chip = { flexDirection: 'row' as const, alignItems: 'center' as const, gap: t.space.xs, paddingHorizontal: t.space.sm,
                 paddingVertical: t.space.xs, borderRadius: t.radius.pill }
  const left = suggestions.filter((s) => !has(s))
  return (
    <View style={{ gap: t.space.sm }}>
      <TextField label={label} hint={hint} value={draft} placeholder={placeholder} autoCapitalize="none" returnKeyType="done" maxLength={40}
                 onChangeText={(v) => (v.includes(',') ? keep(v) : setDraft(v))} onSubmitEditing={() => keep(draft)} />
      {words.length || left.length ? (
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: t.space.sm, paddingHorizontal: t.space.md }}>
          {words.map((w) => (
            <Press key={w} accessibilityRole="button" accessibilityLabel={`Stop catching ${w}`} hitSlop={slop} onPress={() => onChange(words.filter((x) => x !== w))}
                   style={[chip, { borderWidth: t.stroke.hairline, borderColor: t.color.surfaceRaised, backgroundColor: t.color.surfaceRaised }]}
                   pressedStyle={{ backgroundColor: t.color.border }}>
              <Text variant="captionStrong">{w}</Text>
              <Icon name="close" size="xs" tone="secondary" />
            </Press>
          ))}
          {words.length < max ? left.map((s) => (
            <Press key={s} accessibilityRole="button" accessibilityLabel={`Catch ${s}`} hitSlop={slop} onPress={() => keep(s)}
                   style={[chip, { borderWidth: t.stroke.hairline, borderColor: t.color.border, backgroundColor: t.color.surface }]}
                   pressedStyle={{ backgroundColor: t.color.surfaceRaised }}>
              <Icon name="add" size="xs" tone="secondary" />
              <Text variant="captionStrong" tone="secondary">{s}</Text>
            </Press>
          )) : null}
        </View>
      ) : null}
    </View>
  )
}
