import { View } from 'react-native'
import Svg, { Path } from 'react-native-svg'
import { useTheme } from '../../theme'

/** A QR code to scan with a phone's camera, from rows of '1' (dark) and '0' (light), as the server sends them
 *  (spike/qr.py). Always dark on white with a quiet edge, in both themes, so every camera reads it. */
export function QRCode({ rows, size = 220, label }: { rows: string[]; size?: number; label: string }) {
  const t = useTheme()
  const quiet = 4 // modules of white around it, as the QR standard asks
  const n = rows.length + quiet * 2
  let d = ''
  rows.forEach((row, y) => {
    for (let x = 0; x < row.length; x++) if (row[x] === '1') d += `M${x + quiet} ${y + quiet}h1v1h-1z`
  })
  return (
    <View accessible accessibilityRole="image" accessibilityLabel={label}
          style={{ alignSelf: 'center', backgroundColor: t.color.qrPaper, borderRadius: t.radius.lg, overflow: 'hidden' }}>
      <Svg width={size} height={size} viewBox={`0 0 ${n} ${n}`}>
        <Path d={d} fill={t.color.qrInk} />
      </Svg>
    </View>
  )
}
