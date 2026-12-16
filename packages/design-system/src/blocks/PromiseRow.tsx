import { View } from 'react-native'
import { Avatar } from '../components/Avatar/Avatar'
import { Button } from '../components/Button/Button'
import { ReasonChips } from '../components/Chip/Chip'
import { ListRow } from '../components/ListRow/ListRow'
import { ReviewStrip } from '../components/ReviewStrip/ReviewStrip'
import { Row } from '../components/Stack/Stack'
import { STATUS, StatusBadge, type Status } from '../components/StatusBadge/StatusBadge'
import { SwipeRow, useSwipeTap, type SwipeAction } from '../components/SwipeRow/SwipeRow'
import { Text } from '../components/Text/Text'
import { formatBack } from '../format'
import { useTheme } from '../theme'
import { PromiseSentence } from './PromiseSentence'
import { ago, type PromiseItem } from './types'

/** A promise in a list. With `showPerson`, led by their avatar and name; without, by a state dot. A snoozed one says
 *  when it comes back ("back Thu 18"). */
export function PromiseRow({ item, state, showPerson = true, highlighted, onPress, trailing, leading, onSettle, onShowDone, onShowSettled, onStillOpen }: {
  item: PromiseItem; state: Status; showPerson?: boolean; highlighted?: boolean; onPress?: () => void
  trailing?: SwipeAction; leading?: SwipeAction
  /** Confirms the suggestion when the item looks settled. */
  onSettle?: () => void
  /** A done one whose closing message is in the chat: "Show me" lands on that message. Pass it only when it's there. */
  onShowDone?: () => void
  /** A repeat of something you closed lately ("You answered this on 4 Nov"): "Show me" opens the closed one and
   *  "Still open" drops the suggestion. Given either, the strip offers these two instead of Mark done. */
  onShowSettled?: () => void
  onStillOpen?: () => void
}) {
  const t = useTheme()
  const swipe = useSwipeTap(onPress)
  const closed = state === 'done' || state === 'not needed' || state === 'later'
  // centred on the sentence's first line, which is where the row's words start when there's no name above them
  const dot = <View style={{ width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill, marginTop: (t.type.sentenceSmall.lineHeight - t.size.dot.md) / 2,
                             backgroundColor: state === 'quiet' ? t.color.border : t.color[STATUS[state].color] }} />
  return (
    <SwipeRow trailing={trailing} leading={leading} onDragStart={swipe.dragStart}>
      <ListRow lead={showPerson ? <Avatar name={item.name} size="md" /> : dot} onPress={swipe.tap} highlighted={highlighted}
               title={showPerson ? item.name : undefined}>
        <PromiseSentence item={item} size="small" struck={closed} />
        <Row gap="sm">
          <StatusBadge status={state} />
          <Text variant="caption" tone="tertiary">
            said {ago(item.source_ts)} ago{state === 'later' && item.snoozed_until ? ` · ${formatBack(item.snoozed_until)}` : item.due ? ` · due ${item.due}` : ''}
          </Text>
        </Row>
        {state === 'done' && onShowDone ? <View style={{ alignSelf: 'flex-start', paddingTop: t.space.xs }}><Button label="Show me" size="sm" variant="soft" onPress={onShowDone} /></View> : null}
        {state === 'today' ? <View style={{ paddingTop: t.space.xs }}><ReasonChips reasons={item.reasons} /></View> : null}
        {state === 'settled' && item.suggestion ? (
          <View style={{ paddingTop: t.space.xs }}><ReviewStrip message={item.suggestion} actionLabel={onSettle ? 'Mark done' : undefined} onAction={onSettle}
                       actions={onShowSettled || onStillOpen ? [...(onShowSettled ? [{ label: 'Show me', onPress: onShowSettled }] : []),
                                                                 ...(onStillOpen ? [{ label: 'Still open', onPress: onStillOpen }] : [])] : undefined} /></View>
        ) : null}
      </ListRow>
    </SwipeRow>
  )
}
