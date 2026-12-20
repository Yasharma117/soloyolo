import { useEffect, useRef, useState, type ComponentRef, type ReactNode } from 'react'
import { View } from 'react-native'
import Animated, { Keyframe } from 'react-native-reanimated'
import { useSafeAreaFrame, useSafeAreaInsets } from 'react-native-safe-area-context'
import { haptic, Press } from '../../motion'
import { gesture } from '../../tokens'
import { useTheme } from '../../theme'
import { Icon, type IconName } from '../Icon/Icon'
import { Overlay } from '../Overlay/Overlay'
import { Scrim } from '../Overlay/Scrim'
import { Text } from '../Text/Text'

export type MenuAction = {
  /** Verb first, at most three words: "Mark done", "Snooze a day". */
  label: string
  icon: IconName
  onPress: () => void
  /** Red, for the one action that destroys something. Not needed is not destructive. */
  danger?: boolean
}

/** Where the pressed thing is on screen (measureInWindow), so its lifted copy sits right over it. */
export type MenuAnchor = { x: number; y: number; width: number; height: number }

export type ActionMenuProps = {
  open: boolean
  onClose: () => void
  /** What was pressed, lifted above the menu so you can see what the actions apply to (Todoist's long-press). */
  preview?: ReactNode
  /** Actions in groups; a gap separates the groups. */
  groups: MenuAction[][]
  /** Where the pressed thing is. With it, `preview` is laid out full width at that height, exactly over the original
   *  (render it as it is on the page), and the actions open under it, or the pair moves up just enough to fit. Without
   *  it, both sit at the bottom near the thumb. */
  anchor?: MenuAnchor
  /** Opened from a tab: keep the actions above the floating tab bar rather than over it. */
  aboveTabBar?: boolean
}

// Grows from 95% like ConfirmDialog: it arrives, it doesn't explode. Only scale moves, never opacity: on an Android with
// animations off a layout animation can stop at its first frame, and a fade stopped there leaves the menu invisible over
// a scrim that eats every tap. The scrim (Scrim) fades on its own, beside the menu rather than around it, on a timing that
// can't stall.
const arrive = (ms: number, from: number) =>
  new Keyframe({ 0: { transform: [{ scale: from }] }, 100: { transform: [{ scale: 1 }] } }).duration(ms)

type Rect = { x: number; y: number; width: number; height: number }
type Listener = { rows: () => Promise<(Rect | null)[]>; light: (i: number | null) => void; pick: (i: number) => void }

/**
 * Hold, slide, release. The finger that held a card is often still down when its menu opens. The card passes that
 * finger here (window coordinates): once it has moved `gesture.slideArm` points from where the hold opened the menu,
 * the row under it lights up, with a tick per row change, and letting go on a row picks it. It disarms when it comes
 * back within `gesture.slideDisarm` of the start, and a lit row stays lit until the finger is `slideDisarm` past its
 * edge, so a row doesn't flicker on its border. A finger that never moves (or lets go on no row) leaves the menu open,
 * as before: tap a row later. One menu is open at a time, so one finger is followed at a time.
 */
export const holdFinger = (() => {
  let menu: Listener | null = null
  let start: { x: number; y: number } | null = null
  let armed = false
  let rects: (Rect | null)[] | null = null
  let measuring = false
  let lit: number | null = null
  const set = (i: number | null) => {
    if (i === lit) return
    lit = i
    menu?.light(i)
    if (i !== null) haptic.tick()
  }
  const inside = (r: Rect, x: number, y: number, pad: number) =>
    x >= r.x - pad && x <= r.x + r.width + pad && y >= r.y - pad && y <= r.y + r.height + pad
  const reset = () => { start = null; armed = false; rects = null; measuring = false; lit = null }
  return {
    /** The hold opened a menu with the finger at (x, y). */
    begin(x: number, y: number) { reset(); start = { x, y } },
    move(x: number, y: number) {
      const arm = gesture.slideArm
      const disarm = gesture.slideDisarm
      if (!start || !menu) return
      const d = Math.hypot(x - start.x, y - start.y)
      if (!armed && d >= arm) armed = true
      else if (armed && d < disarm) armed = false
      if (!armed) return set(null)
      if (!rects) {
        // measured once the finger first arms, after the menu has finished growing in
        if (!measuring && menu) {
          measuring = true
          const m = menu
          void m.rows().then((r) => { if (menu === m) rects = r; measuring = false })
        }
        return
      }
      const keep = lit !== null && rects[lit] && inside(rects[lit]!, x, y, disarm)
      if (keep) return
      const hit = rects.findIndex((r) => !!r && inside(r, x, y, 0))
      set(hit < 0 ? null : hit)
    },
    /** The finger left the glass (`up`) or the system took it (`up` false). Only a lift on a lit row picks it. */
    end(up: boolean) {
      const i = lit
      const m = menu
      if (lit !== null) m?.light(null)
      reset()
      if (up && i !== null) m?.pick(i)
    },
    attach(l: Listener) { menu = l; return () => { if (menu === l) { menu = null; reset() } } },
  }
})()

/**
 * What a long-press opens: the pressed thing lifted, and its actions under it, near the thumb. A haptic on open.
 * Picking an action closes the menu first, so a sheet the action opens (ReasonSheet) doesn't stack on it.
 */
export function ActionMenu({ open, onClose, preview, groups, anchor, aboveTabBar }: ActionMenuProps) {
  const t = useTheme()
  const insets = useSafeAreaInsets()
  const { height: screen } = useSafeAreaFrame()
  const [menuH, setMenuH] = useState(0)
  // lifted in place: the copy sits over the original; if the menu wouldn't fit under it, both move up just enough
  const gap = t.space.md
  // the lowest the actions go: above the screen's edge, or above the floating tab bar (placed as FloatingTabBar places it)
  const floor = aboveTabBar ? screen - Math.max(insets.bottom + t.space.xs, t.space.lg) - t.size.tabBar - t.space.sm
    : screen - Math.max(insets.bottom, t.space.lg) - t.space.sm
  // before the first layout, estimate the menu from its rows and group gaps
  const pad = t.layout.rowPaddingY
  const rowH = t.type.bodyLarge.lineHeight + 2 * pad
  const guess = menuH || groups.reduce((h, g, gi) => h + g.length * rowH + (gi ? t.space.sm : 0), 0)
  const ceiling = insets.top + t.space.sm
  // a preview taller than the room left above the actions is cut at the bottom, so the actions always stay on screen
  const room = Math.max(0, floor - ceiling - guess - gap)
  const shown = anchor ? Math.min(anchor.height, room) : 0
  const top = anchor ? Math.max(ceiling, Math.min(anchor.y, floor - guess - gap - shown)) : 0
  useEffect(() => {
    if (open) haptic.hold()
  }, [open])
  // rows in order across the groups, for a finger sliding over them (holdFinger)
  const flat = groups.flat()
  const refs = useRef<(ComponentRef<typeof View> | null)[]>([])
  const [lit, setLit] = useState<number | null>(null)
  const latest = useRef({ flat, onClose })
  latest.current = { flat, onClose }
  useEffect(() => {
    if (!open) return
    setLit(null)
    return holdFinger.attach({
      rows: () => Promise.all(latest.current.flat.map((_, i) => new Promise<Rect | null>((done) => {
        const r = refs.current[i]
        if (!r) return done(null)
        r.measureInWindow((x, y, width, height) => done(width && height ? { x, y, width, height } : null))
      }))),
      light: setLit,
      pick: (i) => { const a = latest.current.flat[i]; if (!a) return; latest.current.onClose(); a.onPress() },
    })
  }, [open])
  const list = (
    <Animated.View entering={arrive(t.motion.fast, t.scale.menuFrom)} accessibilityViewIsModal accessibilityRole="menu" onAccessibilityEscape={onClose}
                   style={{ backgroundColor: t.color.surface, borderRadius: t.radius.xl, overflow: 'hidden', shadowColor: t.color.shadow, ...t.shadow.floating }}>
      {groups.map((g, gi) => (
        <View key={gi}>
          {gi ? <View style={{ height: t.space.sm, backgroundColor: t.color.surfaceRaised }} /> : null}
          {g.map((a, i) => {
            const n = flat.indexOf(a)
            return (
              <View key={a.label} ref={(r) => { refs.current[n] = r }} collapsable={false}>
                <Press accessibilityRole="menuitem" onPress={() => { onClose(); a.onPress() }} pressScale={1}
                       pressedStyle={{ backgroundColor: t.color.surfaceRaised }}
                       style={[{ flexDirection: 'row', alignItems: 'center', gap: t.space.md, paddingHorizontal: t.layout.groupPadding, paddingVertical: pad,
                                 borderTopWidth: i ? t.stroke.hairline : 0, borderTopColor: t.color.border },
                               lit === n && { backgroundColor: t.color.surfaceRaised }]}>
                  <Icon name={a.icon} size="lg" tone={a.danger ? 'danger' : 'primary'} />
                  <Text variant="bodyLarge" tone={a.danger ? 'danger' : 'primary'}>{a.label}</Text>
                </Press>
              </View>
            )
          })}
        </View>
      ))}
    </Animated.View>
  )
  // tap outside to close; hidden from accessibility, since every action is in the menu
  const scrim = (
    <Scrim onPress={onClose} />
  )
  return (
    <Overlay open={open} onClose={onClose}>
      {open ? (
        anchor ? (
          <View style={{ flex: 1 }}>
            {scrim}
            {preview ? <View pointerEvents="none" style={{ position: 'absolute', top, left: 0, right: 0, height: shown, overflow: 'hidden' }}>{preview}</View> : null}
            <View onLayout={(e) => setMenuH(e.nativeEvent.layout.height)}
                  style={{ position: 'absolute', top: top + shown + gap, left: t.layout.gutter, right: t.layout.gutter }}>
              {list}
            </View>
          </View>
        ) : (
          <View style={{ flex: 1, justifyContent: 'flex-end', gap,
                         paddingHorizontal: t.layout.gutter, paddingBottom: screen - floor }}>
            {scrim}
            {preview ? <Animated.View entering={arrive(t.motion.fast, t.scale.menuFrom)} pointerEvents="none" style={{ maxHeight: room, overflow: 'hidden' }}>{preview}</Animated.View> : null}
            {list}
          </View>
        )
      ) : null}
    </Overlay>
  )
}
