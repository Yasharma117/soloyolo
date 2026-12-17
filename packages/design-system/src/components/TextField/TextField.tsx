import { useState } from 'react'
import { TextInput, View, type TextInputProps } from 'react-native'
import { useTheme } from '../../theme'
import { Text } from '../Text/Text'

export type TextFieldProps = Pick<TextInputProps, 'value' | 'onChangeText' | 'placeholder' | 'autoFocus' | 'keyboardType' | 'returnKeyType'
  | 'onSubmitEditing' | 'autoCapitalize' | 'maxLength' | 'multiline' | 'secureTextEntry' | 'autoComplete'> & {
  /** Sentence case, a noun: "Note", "Name". Also what a screen reader says. */
  label: string
  /** One line under the field: "Only you see notes." Replaced by the error when there is one. */
  hint?: string
  /** Name the problem and the next step: "Add a name, or go back." */
  error?: string
  /** Inside a card that already names it (a SectionCard titled "Your note"): no edge, no fill, no visible label. The
   *  label is still what a screen reader says, and the text sits on the card's own left edge. */
  bare?: boolean
}

/**
 * Type a few words or a note. Paper-white on the page, a firm edge while you type. Multiline grows to a note's size.
 * The label and the hint sit on the field's outer edge, the same edge as the title above and the rest of the sheet or
 * card; only the typed text is inset, inside the box.
 */
export function TextField({ label, hint, error, multiline, maxLength, value, bare, ...rest }: TextFieldProps) {
  const t = useTheme()
  const [focused, setFocused] = useState(false)
  const edge = error ? t.color.danger : focused ? t.color.textPrimary : t.color.border
  // Typed text is bodyLarge. A one-line input takes no line height, which shifts its text on iOS.
  const { fontSize, fontWeight, letterSpacing, lineHeight } = t.type.bodyLarge
  const inset = bare ? t.space.none : t.space.md
  const box = bare
    ? { paddingVertical: t.space.none, backgroundColor: 'transparent' }
    : { paddingVertical: multiline ? t.space.md : t.space.none, borderRadius: t.radius.lg, borderWidth: focused || error ? t.stroke.thin : t.stroke.hairline,
        borderColor: edge, backgroundColor: t.color.surface }
  return (
    <View style={{ gap: t.space.sm }}>
      {bare ? null : <Text variant="smallStrong" tone="secondary">{label}</Text>}
      <TextInput value={value} multiline={multiline} maxLength={maxLength} accessibilityLabel={label}
                 placeholderTextColor={t.color.textTertiary} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
                 textAlignVertical={multiline ? 'top' : 'center'} {...rest}
                 style={[{ minHeight: multiline ? t.size.noteField : t.size.control.md, paddingHorizontal: inset, ...box,
                           color: t.color.textPrimary, fontSize, fontWeight, letterSpacing },
                         multiline && { lineHeight }]} />
      {error || hint || (multiline && maxLength) ? (
        <View style={{ flexDirection: 'row', gap: t.space.md }}>
          <Text variant="caption" tone={error ? 'danger' : 'tertiary'} style={{ flex: 1 }}>{error ?? hint ?? ''}</Text>
          {multiline && maxLength ? <Text variant="caption" tone="tertiary">{`${value?.length ?? 0}/${maxLength}`}</Text> : null}
        </View>
      ) : null}
    </View>
  )
}
