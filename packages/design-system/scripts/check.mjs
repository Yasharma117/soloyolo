// The design system's gate (CI runs it): npm run check -w @soloyolo/design-system
//
// Every look comes from src/tokens. In the package and in the app's screens (mobile/src), it fails on:
//   - a raw color (hex, rgb, rgba)                   use useTheme().color.*, or add a semantic token
//   - fontSize, lineHeight, fontWeight, letterSpacing use a <Text variant>, or add a step to `type`
//   - a raw number for gap, padding, margin, radius   use t.space / t.layout / t.radius / t.size
//   - arithmetic on a token (t.space.md + 2)          pick the step, or add a named size
//   - a raw border width                              use t.stroke
//   - a raw animation duration                        use t.motion
// It also measures every text color against the backgrounds it sits on, in both themes (CONTRAST, below).
// A line that has to break a rule says why with `// ds-allow: <reason>` on that line. A whole file that isn't app
// UI (the web preview frame) says `// ds-allow-file: <reason>` in its first lines. Colors have no escape hatch.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const pkg = new URL('../src', import.meta.url).pathname
const app = new URL('../../../mobile/src', import.meta.url).pathname
const repo = new URL('../../..', import.meta.url).pathname

const RULES = [
  { name: 'raw color', re: /['"`]#[0-9a-fA-F]{3,8}['"`]|rgba?\(/, hard: true },
  { name: 'type outside the scale', re: /\b(fontSize|lineHeight|fontWeight|letterSpacing)\s*:/, skip: (f) => f.endsWith('Text/Text.tsx') },
  { name: 'raw spacing', re: /\b(gap|rowGap|columnGap|padding|paddingHorizontal|paddingVertical|paddingTop|paddingBottom|paddingLeft|paddingRight|margin|marginHorizontal|marginVertical|marginTop|marginBottom|marginLeft|marginRight)\s*:\s*-?(?:[1-9]\d*(?:\.\d+)?|0\.\d+)\b/ },
  { name: 'raw radius', re: /\bborder(?:\w*)Radius\s*:\s*[1-9]\d*/ },
  { name: 'arithmetic on a token', re: /\bt\.(space|layout|radius|size)\.[\w.]+\s*[-+*/]\s*\d|\d\s*[-+*/]\s*t\.(space|layout|radius|size)\./ },
  { name: 'raw border width', re: /\bborder\w*Width\s*:\s*(?:0?\.\d+|[1-9])/ },
  { name: 'raw duration', re: /\.duration\(\s*\d|\bduration\s*:\s*\d|\.delay\(\s*[1-9]/ },
]

const bad = []
function walk(dir) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f)
    if (statSync(p).isDirectory()) { if (f !== 'tokens' && f !== 'node_modules') walk(p); continue }
    if (!/\.(ts|tsx)$/.test(f)) continue
    const lines = readFileSync(p, 'utf8').split('\n')
    const fileAllowed = lines.slice(0, 5).some((l) => l.includes('ds-allow-file:'))
    lines.forEach((line, i) => {
      const code = line.replace(/\/\/.*$/, (c) => (c.includes('ds-allow') ? c : '')) // comments don't count
      const allowed = /ds-allow:\s*\S/.test(line)
      for (const r of RULES) {
        if (r.skip?.(p)) continue
        if (!r.hard && (allowed || fileAllowed)) continue
        if (r.re.test(code)) bad.push(`${relative(repo, p)}:${i + 1}: ${r.name}: ${line.trim().slice(0, 140)}`)
      }
    })
  }
}
walk(pkg)
walk(app)

// Contrast (WCAG 2): 4.5:1 is the least for small text (AA), 7:1 for text people read rather than glance at (AAA).
const PAGE = ['background', 'surface']
const EVERYWHERE = [...PAGE, 'wash', 'surfaceRaised', 'cardWarmFrom', 'cardWarmTo', 'glowWarm', 'glowCool']
const CONTRAST = [
  ['textPrimary', 7, [...EVERYWHERE, 'accentSoft']],
  ['textSecondary', 7, PAGE],
  ['textSecondary', 4.5, EVERYWHERE],
  ['textTertiary', 4.5, EVERYWHERE],
  ['accentText', 4.5, [...PAGE, 'surfaceRaised', 'accentSoft']],
  ['successText', 4.5, [...PAGE, 'surfaceRaised', 'successSoft']],
  ['dangerText', 4.5, [...PAGE, 'surfaceRaised', 'dangerSoft']],
  ['infoText', 4.5, [...PAGE, 'surfaceRaised', 'infoSoft']],
  ['onInverse', 4.5, ['inverse']],
  ['onWarm', 4.5, ['warmFrom', 'warmTo']],
]
// Read as text, because the tokens file is TypeScript that imports react-native. A token this can't resolve fails too.
const tokens = readFileSync(join(pkg, 'tokens/index.ts'), 'utf8')
const palette = {}
for (const [, hue, steps] of tokens.match(/const palette = \{([\s\S]*?)\n\}/)[1].matchAll(/^\s+(\w+): \{([^}]*)\}/gm)) {
  for (const [, step, hex] of steps.matchAll(/(\w+): '(#[0-9a-f]{6})'/g)) palette[`${hue}.${step}`] = hex
}
function theme(name) {
  const block = tokens.match(new RegExp(`const ${name}\\b[^=]*= \\{([\\s\\S]*?)\\n\\}`))[1]
  return Object.fromEntries([...block.matchAll(/^\s+(\w+): palette\.(\w+)(?:\[(\d+)\]|\.(\w+))/gm)].map(([, token, hue, n, s]) => [token, palette[`${hue}.${n ?? s}`]]))
}
const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}
const faint = []
for (const name of ['light', 'dark']) {
  const c = theme(name)
  for (const [ink, least, grounds] of CONTRAST) for (const ground of grounds) {
    if (!c[ink] || !c[ground]) { faint.push(`${name}: can't read ${c[ink] ? ground : ink} from src/tokens`); continue }
    const got = contrast(c[ink], c[ground])
    if (got < least) faint.push(`${name}: ${ink} on ${ground} is ${got.toFixed(2)}:1, needs ${least}:1`)
  }
}

if (faint.length) console.error(`${faint.length} text colors are too faint to read (CONTRAST in scripts/check.mjs):\n` + faint.join('\n') + '\n')
if (bad.length) {
  console.error(`${bad.length} places go around the tokens (see the rules at the top of scripts/check.mjs):\n` + bad.join('\n'))
}
if (bad.length || faint.length) process.exit(1)
console.log('design-system check passed: colors, type, spacing, radii, strokes and durations all come from src/tokens, and every text color has enough contrast')
