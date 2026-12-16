import { useEffect, useState } from 'react'
import { View } from 'react-native'
import { BottomSheet } from '../components/BottomSheet/BottomSheet'
import { Button } from '../components/Button/Button'
import { OptionList } from '../components/OptionList/OptionList'
import { TextField } from '../components/TextField/TextField'
import { useTheme } from '../theme'
import { saySentence } from './PromiseSentence'

/** What a draft needs from a promise: who it's with, who owes it, what it is, and when it's due. `kind` only words the
 *  sheet's subtitle ("Arjun asked you to" against "You said you'd"). */
export type NudgeItem = { name: string; owner: 'me' | 'them'; action: string; due?: string | null; kind?: 'promise' | 'ask' }
/** One ready message: a short label to pick it by, and the words that go in the chat. */
export type NudgeDraft = { key: string; label: string; text: string }

const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/** The name to greet them by, or null when the chat's name isn't a person's ("Sector 72 flat owner", "Nova (AI assistant)"). */
export function greetName(name: string): string | null {
  const n = name.trim()
  if (!n || /[\d()@]/.test(n) || n.split(/\s+/).length > 3) return null
  const first = n.split(/\s+/)[0]!
  const c = first.charAt(0)
  return c !== c.toLowerCase() && c === c.toUpperCase() ? first : null // starts with a capital, as a name does
}

/**
 * When it's due, as it reads in a message: "by tomorrow", "by Friday" within the week, "by 18 Dec" after that.
 * Null when there's no date, or when the date has passed and `future` is set (an update shouldn't promise a past day).
 */
export function byWhen(due: string | null | undefined, now: Date = new Date(), future = false): string | null {
  const d = (due ?? '').trim()
  if (!d) return null
  const iso = d.match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!iso) return `by ${d}` // already words, as the demo writes it: "tomorrow", "Friday"
  const at = new Date(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3]))
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const days = Math.round((at.getTime() - today.getTime()) / 86400e3)
  if (days < 0 && future) return null
  if (days === 0) return 'today'
  if (days === 1) return 'by tomorrow'
  if (days > 1 && days < 7) return `by ${DAYS[at.getDay()]}`
  return `by ${at.getDate()} ${MONTHS[at.getMonth()]}`
}

/**
 * The action as words in a message to them: "Send Rohan the rent agreement scan" to Rohan becomes "send you the rent
 * agreement scan"; "Book Ma’s train ticket" to Ma becomes "book your train ticket". The action is written from your
 * side, so for their promise "you" is you ("Send you the deck" becomes "send me the deck"), and "your" is yours.
 */
export function toThem(action: string, first: string | null, owner: 'me' | 'them'): string {
  let s = action.trim().replace(/[.!?]+$/, '')
  if (owner === 'them') s = s.replace(/\byou\b/gi, 'me')
  s = s.replace(/\byour\b/gi, 'my')
  if (first) {
    const f = esc(first)
    s = s.replace(new RegExp(`\\b${f}[’']s\\b`, 'g'), 'your').replace(new RegExp(`\\b${f}\\b`, 'g'), 'you')
  }
  // lower the first letter unless the word is all capitals (an acronym) or a name we kept
  const w = s.split(/\s+/)[0] ?? ''
  return w.length > 1 && w === w.toUpperCase() ? s : s.charAt(0).toLowerCase() + s.slice(1)
}

/**
 * Two or three short messages in your voice for one promise. Pure: the same item and day give the same words.
 * Their promise gets ways to ask for news; yours gets ways to say you're on it. An amount in the action (₹950) gets a
 * line about the money too, as words only: nothing here is a payment link. Missing name, date or action are left out
 * of the sentence rather than filled with a guess.
 */
export function nudgeDrafts(item: NudgeItem, now: Date = new Date()): NudgeDraft[] {
  const first = greetName(item.name)
  const hi = first ? `Hi ${first},` : 'Hi,'
  const what = item.action.trim() ? toThem(item.action, first, item.owner) : ''
  const money = item.action.match(/₹\s?\d[\d,]*(\.\d+)?/)?.[0].replace(/\s/g, '')
  const forWhat = money ? item.action.slice(item.action.indexOf(money) + money.length).match(/^\s+(for\s.+?)[.!?]*$/)?.[1] : undefined
  const sum = money ? `${money}${forWhat ? ` ${forWhat}` : ''}` : ''
  if (item.owner === 'them') {
    const by = byWhen(item.due, now)
    const out: NudgeDraft[] = [
      { key: 'news', label: 'Ask for news', text: what ? `${hi} you mentioned you’d ${what}${by ? ` ${by}` : ''}. Any news on that?` : `${hi} any news on what we talked about?` },
      { key: 'able', label: 'Check in gently', text: what ? `${hi} were you able to ${what}? No rush, I wanted to check.` : `${hi} no rush, I wanted to check how it’s going.` },
    ]
    if (money) out.push({ key: 'money', label: 'About the money', text: `${hi} a small reminder about the ${sum}. Whenever it suits you.` })
    return out
  }
  const by = byWhen(item.due, now, true)
  const out: NudgeDraft[] = [
    { key: 'onit', label: 'Say you’re on it', text: what ? `${hi} still on it. I’ll ${what} ${by ?? 'soon'}.` : `${hi} still on it. I’ll get back to you ${by ?? 'soon'}.` },
    { key: 'sorry', label: 'Sorry for the wait', text: what ? `${hi} sorry this is taking a while. I haven’t forgotten, I’ll ${what} ${by ?? 'soon'}.` : `${hi} sorry this is taking a while. I haven’t forgotten.` },
  ]
  if (money) out.push({ key: 'money', label: 'Ask about the money', text: `${hi} shall I send the ${sum}?` })
  return out
}

export type NudgeSheetProps = {
  open: boolean
  /** The promise to write about. Null keeps the sheet shut. */
  item: NudgeItem | null
  /** Their WhatsApp number is known, so the message can open there with the words filled in. */
  whatsapp: boolean
  /** Opens WhatsApp with the words in the box. You press Send there. */
  onWhatsApp: (text: string) => void
  /** Hands the words to the phone's share sheet (copy, or any other app). */
  onShare: (text: string) => void
  onClose: () => void
}

/**
 * A few ready messages for one promise: pick one, change the words, open it in WhatsApp or share it. soloyolo never
 * sends anything; the sheet ends where your own app starts, with the words filled in.
 */
export function NudgeSheet({ open, item, whatsapp, onWhatsApp, onShare, onClose }: NudgeSheetProps) {
  const t = useTheme()
  const drafts = item ? nudgeDrafts(item) : []
  const [pick, setPick] = useState('')
  const [text, setText] = useState('')
  // a new promise starts on its first draft; picking another replaces the words in the box
  const first = drafts[0]
  useEffect(() => {
    if (open && first) { setPick(first.key); setText(first.text) }
  }, [open, first?.key, first?.text]) // the words, not the object: a screen may rebuild the item on every render
  const choose = (key: string) => {
    setPick(key)
    setText(drafts.find((d) => d.key === key)?.text ?? '')
  }
  const words = text.trim()
  return (
    <BottomSheet open={open && !!item} onClose={onClose} title="Draft a message" subtitle={item ? saySentence({ ...item, kind: item.kind ?? 'promise' }) : undefined}
                 footer={(
                   <View style={{ gap: t.space.sm }}>
                     {whatsapp ? <Button label="Open in WhatsApp" variant="primary" icon="logo-whatsapp" disabled={!words} onPress={() => onWhatsApp(words)} /> : null}
                     <Button label="Share text" variant={whatsapp ? 'secondary' : 'primary'} disabled={!words} onPress={() => onShare(words)} />
                   </View>
                 )}>
      {item ? (
        <View style={{ gap: t.space.lg }}>
          <OptionList label="Pick a message" value={pick} onChange={choose}
                      options={drafts.map((d) => ({ value: d.key, label: d.label, description: d.text }))} />
          {/* the reassurance is the field's hint: one caption row with the count, on the field's edge */}
          <TextField label="Your message" value={text} onChangeText={setText} multiline maxLength={600}
                     hint="Nothing is sent from soloyolo. You press Send yourself." />
        </View>
      ) : null}
    </BottomSheet>
  )
}
