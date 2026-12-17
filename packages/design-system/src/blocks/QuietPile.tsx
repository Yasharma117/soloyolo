import { View } from 'react-native'
import { Facepile } from '../components/Avatar/Avatar'
import { Icon } from '../components/Icon/Icon'
import { RollingNumber } from '../components/RollingNumber/RollingNumber'
import { Row } from '../components/Stack/Stack'
import { Surface } from '../components/Surface/Surface'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

/** Everything assumed done, gathered into one pile (HEY's Reply Later stack), under a "Quiet" section label. Its count
 *  rolls when it changes. */
export function QuietPile({ names, onPress }: { names: string[]; onPress?: () => void }) {
  const t = useTheme()
  const firsts = [...new Set(names.map((n) => n.split(' ')[0]!))]
  return (
    <View style={{ marginHorizontal: t.layout.gutter }}>
      <Surface variant="outline" radius="xl" onPress={onPress} style={{ padding: t.space.lg }}>
        <Row gap="md">
          <Facepile names={names} size="sm" />
          <View style={{ flex: 1, gap: t.layout.tight }}>
            {/* the count rolls when something joins or leaves the pile. "5 things": the section label above already says quiet */}
            <RollingNumber value={names.length} after={names.length === 1 ? ' thing' : ' things'} variant="bodyStrong" />
            <Text variant="small" tone="secondary" numberOfLines={1}>{firsts.slice(0, 3).join(', ')}{firsts.length > 3 ? ' and others' : ''}</Text>
          </View>
          <Icon name="chevron-forward" size="md" tone="tertiary" />
        </Row>
      </Surface>
    </View>
  )
}
