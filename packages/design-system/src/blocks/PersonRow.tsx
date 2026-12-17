import { Avatar } from '../components/Avatar/Avatar'
import { NetworkIcon } from '../components/Icon/Icon'
import { ListRow } from '../components/ListRow/ListRow'
import { Row } from '../components/Stack/Stack'
import { Text } from '../components/Text/Text'
import { ago } from './types'

/** A person in a list: who, which apps, what's open between you, when you last talked. */
export function PersonRow({ name, networks = [], youOwe = 0, theyOwe = 0, last, divider, onPress }: {
  name: string; networks?: string[]; youOwe?: number; theyOwe?: number; last: number
  /** The hairline under the row (ListRow's). Off on the last row of a list. */
  divider?: boolean
  onPress?: () => void
}) {
  return (
    <ListRow
      lead={<Avatar name={name} size="lg" />}
      onPress={onPress}
      divider={divider}
      title={<Row gap="xs"><Text variant="bodyStrong" numberOfLines={1} style={{ flexShrink: 1 }}>{name}</Text>{networks.slice(0, 2).map((n) => <NetworkIcon key={n} network={n} />)}</Row>}
      subtitle={
        <Text variant="small" tone="tertiary">
          {/* sentence case: the line starts with a capital, whichever part comes first */}
          {youOwe ? <Text variant="smallStrong" tone="accent">You owe {youOwe}</Text> : null}
          {theyOwe ? `${youOwe ? ' · owes' : 'Owes'} you ${theyOwe}` : ''}{!youOwe && !theyOwe ? 'Nothing open' : ''}
        </Text>
      }
      trailing={<Text variant="caption" tone="tertiary">{ago(last)}</Text>}
    />
  )
}
