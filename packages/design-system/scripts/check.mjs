// The design system's gate (CI runs it): npm run check -w @soloyolo/design-system
//
// Every look comes from src/tokens. In the package and in the app's screens (mobile/src), it fails on:
//   - a raw color (hex, rgb, rgba)                   use useTheme().color.*, or add a semantic token
//   - fontSize, lineHeight, fontWeight, letterSpacing use a <Text variant>, or add a step to `type`
//   - a raw number for gap, padding, margin, radius   use t.space / t.layout / t.radius / t.size
//   - arithmetic on a token (t.space.md + 2)          pick the step, or add a named size
//   - a raw border width                              use t.stroke
//   - a raw animation duration                        use t.motion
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
if (bad.length) {
  console.error(`${bad.length} places go around the tokens (see the rules at the top of scripts/check.mjs):\n` + bad.join('\n'))
  process.exit(1)
}
console.log('design-system check passed: colors, type, spacing, radii, strokes and durations all come from src/tokens')
