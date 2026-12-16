import { useState } from 'react'
import { Pressable, View } from 'react-native'
import { Icon } from '../components/Icon/Icon'
import { Text } from '../components/Text/Text'
import { TextField } from '../components/TextField/TextField'
import { useTheme } from '../theme'

/**
 * A few words, typed and kept as chips: "Still catch these words" when muting a chat. Type one and press return
 * (or a comma) to keep it; tap a kept word to take it off; tap a suggestion to add it.
 */
export function KeywordField({ label, hint, words, onChange, suggestions = [], max = 10, placeholder }: {
  label: string; hint?: string; words: string[]; onChange: (words: string[]) => void
  /** Offered under the field until picked: "₹", "rent". */
  suggestions?: string[]; max?: number; placeholder?: string
}) {
  const t = useTheme()
  const [draft, setDraft] = useState('')
  const has = (w: string) => words.some((x) => x.toLocaleLowerCase() === w.toLocaleLowerCase())
  const keep = (typed: string) => {
    const next = [...words]
    for (const part of typed.split(',')) {
      const w = part.trim().replace(/\s+/g, ' ')
      if (w && next.length < max && !next.some((x) => x.toLocaleLowerCase() === w.toLocaleLowerCase())) next.push(w)
    }
    if (next.length !== words.length) onChange(next)
    setDraft('')
  }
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
            <Pressable key={w} accessibilityRole="button" accessibilityLabel={`Stop catching ${w}`} onPress={() => onChange(words.filter((x) => x !== w))}
                       style={({ pressed }) => [chip, { backgroundColor: pressed ? t.color.surfaceRaised : t.color.accentSoft }]}>
              <Text variant="captionStrong" tone="accent">{w}</Text>
              <Icon name="close" size="xs" tone="accent" />
            </Pressable>
          ))}
          {words.length < max ? left.map((s) => (
            <Pressable key={s} accessibilityRole="button" accessibilityLabel={`Catch ${s}`} onPress={() => keep(s)}
                       style={({ pressed }) => [chip, { borderWidth: t.stroke.hairline, borderColor: t.color.border,
                                                        backgroundColor: pressed ? t.color.surfaceRaised : t.color.surface }]}>
              <Icon name="add" size="xs" tone="secondary" />
              <Text variant="caption" tone="secondary">{s}</Text>
            </Pressable>
          )) : null}
        </View>
      ) : null}
    </View>
  )
}
