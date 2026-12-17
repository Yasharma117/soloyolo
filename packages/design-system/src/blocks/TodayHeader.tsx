import { View } from 'react-native'
import { DotGrid } from '../components/DotGrid/DotGrid'
import { Row } from '../components/Stack/Stack'
import { Text } from '../components/Text/Text'
import { useTheme } from '../theme'

const WORDS = ['nothing', 'one thing', 'two things', 'three things']

function greeting(d: Date) {
  const h = d.getHours()
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
}

/** The top of Today (Atoms): the date as a small label, then a serif greeting that says how much is owed.
 *  `failed`: the list didn't load, so the greeting says so instead of "reading your promises...". */
export function TodayHeader({ count, failed, now = new Date() }: { count: number | null; failed?: boolean; now?: Date }) {
  const t = useTheme()
  // month first whatever the phone's locale, as every date in the app: "Wednesday, December 17"
  const date = now.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })
  return (
    <View>
      <DotGrid />
      <View style={{ paddingHorizontal: t.layout.gutter, paddingTop: t.space.md, paddingBottom: t.layout.sectionGap, gap: t.space.md }}>
        <Row gap="sm">
          <View style={{ width: t.size.dot.md, height: t.size.dot.md, borderRadius: t.radius.pill, backgroundColor: t.color.accent }} />
          <Text variant="label" tone="secondary">{date}</Text>
        </Row>
        <Text variant="headline">
          {greeting(now)},{'\n'}
          {count === null
            ? <Text variant="headline" tone="tertiary">{failed ? 'your promises didn’t load.' : 'reading your promises...'}</Text>
            : <Text variant="headline" tone="tertiary">you have <Text variant="headline">{WORDS[count] ?? `${count} things`}</Text> {count ? 'to do today.' : 'owed today.'}</Text>}
        </Text>
      </View>
    </View>
  )
}
