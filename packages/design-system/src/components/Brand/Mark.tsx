import Svg, { Defs, Ellipse, G, LinearGradient, Path, Stop } from 'react-native-svg'
import { useTheme } from '../../theme'
import { LOCKUP, MARK } from './paths'

const { stroke, eye, check, smile, smileGradient } = MARK
export const CHECK_D = `M${check.from.join(' ')} L${check.vertex.join(' ')} L${check.to.join(' ')}`

/** The smile's gradient. Its id is per use, so two marks on one screen don't share one by accident. */
export function SmileGradient({ id }: { id: string }) {
  const t = useTheme()
  return (
    <Defs>
      <LinearGradient id={id} gradientUnits="userSpaceOnUse" x1={smileGradient.x1} y1={0} x2={smileGradient.x2} y2={0}>
        <Stop offset={0} stopColor={t.color.markFrom} />
        <Stop offset={1} stopColor={t.color.markTo} />
      </LinearGradient>
    </Defs>
  )
}

/** The eye and the smile, in the mark's 1024 space. The check is drawn by whoever holds this, so it can wink. */
export function MarkFace({ gradientId }: { gradientId: string }) {
  const t = useTheme()
  return (
    <>
      <Ellipse cx={eye.cx} cy={eye.cy} rx={eye.rx} ry={eye.ry} fill="none" stroke={t.color.markInk} strokeWidth={stroke} />
      <Path d={smile} fill="none" stroke={`url(#${gradientId})`} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" />
    </>
  )
}

/** soloyolo's mark, Wink: an o, a check and the promise underline as a smile. `size` is the 1024 canvas's side, so a
 *  mark at 240 matches the launch screen's, which is drawn at the same width. */
export function Mark({ size, label = 'soloyolo' }: { size: number; label?: string }) {
  const t = useTheme()
  return (
    <Svg width={size} height={size} viewBox="0 0 1024 1024" accessibilityRole="image" accessibilityLabel={label}>
      <SmileGradient id="mark-smile" />
      <MarkFace gradientId="mark-smile" />
      <Path d={CHECK_D} fill="none" stroke={t.color.markInk} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  )
}

/** The mark beside the wordmark, as in design/logo/wink/lockups. `height` is the lockup's height; it keeps its ratio. */
export function Lockup({ height }: { height: number }) {
  const t = useTheme()
  const [, , w, h] = LOCKUP.viewBox.split(' ').map(Number)
  return (
    <Svg width={(height * w) / h} height={height} viewBox={LOCKUP.viewBox} accessibilityRole="image" accessibilityLabel="soloyolo">
      <SmileGradient id="lockup-smile" />
      <G transform={LOCKUP.mark}>
        <MarkFace gradientId="lockup-smile" />
        <Path d={CHECK_D} fill="none" stroke={t.color.markInk} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" />
      </G>
      <G transform={LOCKUP.word}>
        <Path d={LOCKUP.wordmark} fill={t.color.markInk} />
      </G>
    </Svg>
  )
}
