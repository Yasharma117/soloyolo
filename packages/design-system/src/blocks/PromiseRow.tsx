import { View } from 'react-native'
import { Avatar } from '../components/Avatar/Avatar'
import { Button } from '../components/Button/Button'
import { ReasonChips } from '../components/Chip/Chip'
import { ListRow } from '../components/ListRow/ListRow'
import { ReviewStrip } from '../components/ReviewStrip/ReviewStrip'
import { Row } from '../components/Stack/Stack'
import { StatusBadge, type Status } from '../components/StatusBadge/StatusBadge'
import { SwipeRow, useSwipeTap, type SwipeAction } from '../components/SwipeRow/SwipeRow'
import { Text } from '../components/Text/Text'
import { formatBack, formatDue } from '../format'
import { useTheme } from '../theme'
import { PromiseSentence } from './PromiseSentence'
import { agoText, type PromiseItem } from './types'

/** A promise in a list. With `showPerson`, led by their avatar and name; without, the sentence leads (the StatusBadge
 *  under it carries the state, so there is no second dot). A snoozed one says when it comes back ("back Thu, Dec 18"). */
export function PromiseRow({ item, state, showPerson = true, highlighted, divider, onPress, trailing, leading, onSettle, onShowDone, onShowSettled, onStillOpen }: {
  item: PromiseItem; state: Status; showPerson?: boolean; highlighted?: boolean; onPress?: () => void
  /** The hairline under the row (ListRow's). Off on the last row of a group. */
  divider?: boolean
  trailing?: SwipeAction; leading?: SwipeAction
  /** Confirms the suggestion when the item looks settled. */
  onSettle?: () => void
  /** A done one whose closing message is in the chat: "Show me" lands on that message. Pass it only when it's there. */
  onShowDone?: () => void
  /** A repeat of something you closed lately ("You answered this on Nov 4"): "Show me" opens the closed one and
   *  "Still open" drops the suggestion. Given either, the strip offers these two instead of Mark done. */
  onShowSettled?: () => void
  onStillOpen?: () => void
}) {
  const t = useTheme()
  const swipe = useSwipeTap(onPress)
  const closed = state === 'done' || state === 'not needed' || state === 'later'
  // a "due tomorrow" chip under the line already says when it's due, so the line doesn't say it twice
  const dueChip = state === 'today' && !!item.reasons?.slice(0, 3).some((r) => /^(over)?due\b/i.test(r))
  return (
    <SwipeRow trailing={trailing} leading={leading} onDragStart={swipe.dragStart}>
      <ListRow lead={showPerson ? <Avatar name={item.name} size="md" /> : undefined} onPress={swipe.tap} highlighted={highlighted} divider={divider}
               title={showPerson ? item.name : undefined}>
        <PromiseSentence item={item} size="small" struck={closed} />
        <Row gap="sm">
          <StatusBadge status={state} />
          <Text variant="caption" tone="tertiary">
            said {agoText(item.source_ts)}{state === 'later' && item.snoozed_until ? ` · ${formatBack(item.snoozed_until)}` : item.due && !dueChip ? ` · due ${formatDue(item.due)}` : ''}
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
