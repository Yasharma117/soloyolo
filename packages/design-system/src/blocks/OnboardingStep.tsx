import type { ReactNode } from 'react'
import { View } from 'react-native'
import { Button } from '../components/Button/Button'
import { Icon, type IconName } from '../components/Icon/Icon'
import { Row } from '../components/Stack/Stack'
import { Surface } from '../components/Surface/Surface'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

/** done: finished, shown small with what it gave you. now: the one to do, open. later: waiting its turn. */
export type StepState = 'done' | 'now' | 'later'

/**
 * One step of first run: link WhatsApp, pair Telegram, import an export. Only the step you're on is open, with
 * what it does for you, how to do it (`how`: the line to run on your Mac, selectable; or `children`: a field, a
 * PairingCode, a list of files) and at most one action.
 * A done step says what it brought in ("5,602 messages"), not "Completed".
 */
export function OnboardingStep({ n, icon, title, body, state, how, doneNote, action, children }: {
  n: number; icon: IconName; title: string; body: string; state: StepState; how?: string; doneNote?: string
  action?: { label: string; onPress: () => void; loading?: boolean; disabled?: boolean }
  children?: ReactNode
}) {
  const t = useTheme()
  const now = state === 'now'
  const later = state === 'later'
  const mark = state === 'done' ? t.color.success : now ? t.color.inverse : 'transparent'
  return (
    <View style={{ marginHorizontal: t.layout.gutter }}>
      {/* padded like a SectionCard's rows, so a step's content shares a left edge with the groups between steps */}
      <Surface variant={now ? 'card' : 'outline'} padded={false} style={{ padding: t.layout.groupPadding, gap: t.layout.stackGap }}>
        <Row gap="md">
          <View accessibilityLabel={state === 'done' ? 'Done' : `Step ${n}`}
                style={{ width: t.size.stepMark, height: t.size.stepMark, borderRadius: t.radius.pill, alignItems: 'center', justifyContent: 'center',
                         backgroundColor: mark, borderWidth: later ? t.stroke.thin : 0, borderColor: t.color.border }}>
            {state === 'done' ? <Icon name="checkmark" size="md" tone="onColor" />
              : <Text variant="smallStrong" tone={now ? 'inverse' : 'tertiary'}>{n}</Text>}
          </View>
          {/* a card's heading is sans (the serif is for screen titles and promises), one size in every state */}
          <Text variant="subheading" tone={later ? 'secondary' : 'primary'} style={{ flex: 1 }}>{title}</Text>
          <Icon name={icon} size="lg" tone="tertiary" />
        </Row>
        {state === 'done' && doneNote ? <Text variant="smallStrong" tone="success">{doneNote}</Text> : null}
        {state !== 'done' ? <Text variant={now ? 'body' : 'small'} tone={later ? 'tertiary' : 'secondary'}>{body}</Text> : null}
        {now && how ? (
          <View style={{ backgroundColor: t.color.surfaceRaised, borderRadius: t.radius.lg, padding: t.space.md, gap: t.space.xxs }}>
            <Text variant="label" tone="tertiary">On your Mac</Text>
            <Text variant="smallStrong" selectable>{how}</Text>
          </View>
        ) : null}
        {now ? children : null}
        {now && action ? <Button label={action.label} variant="primary" onPress={action.onPress} loading={action.loading} disabled={action.disabled} /> : null}
      </Surface>
    </View>
  )
}

/**
 * A code to type into another app (WhatsApp's "Link with phone number"), large and spaced so it can be read across
 * to a phone, with the steps to get there. Selectable, and read out character by character.
 */
export function PairingCode({ code, steps }: { code: string; steps: string[] }) {
  const t = useTheme()
  return (
    <View style={{ gap: t.space.md }}>
      {/* raised like the line to run on your Mac: a value to read across, not something urgent, so not marigold */}
      <View style={{ alignItems: 'center', paddingVertical: t.space.lg, borderRadius: t.radius.lg, backgroundColor: t.color.surfaceRaised }}>
        <Text variant="code" selectable accessibilityLabel={code.split('').join(' ')}>{code}</Text>
      </View>
      <View style={{ gap: t.space.xs }}>
        {steps.map((s, i) => (
          <Row key={s} gap="sm" align="flex-start">
            <Text variant="smallStrong" tone="tertiary" style={{ width: t.space.lg }}>{i + 1}</Text>
            <Text variant="small" tone="secondary" style={{ flex: 1 }}>{s}</Text>
          </Row>
        ))}
      </View>
    </View>
  )
}
