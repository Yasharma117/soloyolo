// The nudge draft: a few ready messages for one promise, opened in the person's WhatsApp chat or handed to the share
// sheet. soloyolo never sends them; you press Send in your own app.
import { NudgeSheet } from '@soloyolo/design-system'
import { useState } from 'react'
import { Linking, Share } from 'react-native'
import { useData } from './api'
import type { Item, Person } from './types'

/** Their WhatsApp number as digits, the way wa.me wants it, or null when soloyolo doesn't have a whole one. */
export function waNumber(person: Pick<Person, 'handles'> | null | undefined): string | null {
  for (const h of person?.handles ?? []) {
    if (h.network !== 'whatsapp') continue
    // a JID: '9198...@s.whatsapp.net', maybe with a device ('9198...:7@...'). A '...@lid' is a privacy id, not a
    // number, and a group or a broadcast is no one's number: wa.me would open the wrong chat or none.
    const [user = '', server] = h.address.split('@')
    if (server !== undefined && server !== 's.whatsapp.net' && server !== 'c.us') continue
    const digits = (server === undefined ? user : user.split(':')[0]!).replace(/\D/g, '')
    if (digits.length >= 8 && digits.length <= 15) return digits
  }
  return null
}

/** A link that opens their chat with the words filled in, or, with no number, WhatsApp's own chat picker with the
 *  words filled in. Untested on real phones: WhatsApp may drop the text. */
export const waLink = (phone: string | null, text: string) => `https://wa.me/${phone ?? ''}?text=${encodeURIComponent(text)}`

// The share sheet opens over the sheet and the sheet closes once it's done: closing first would take the share
// sheet down with it on iOS, where it is presented from the sheet's window.
const share = (text: string, then?: () => void) => { void Share.share({ message: text }).catch(() => undefined).finally(then) }

/** Mount once on a screen; pass the promise to open it, null to close. It keeps the last one while it slides away. */
export function Nudge({ item, onClose }: { item: Item | null; onClose: () => void }) {
  const [last, setLast] = useState<Item | null>(item)
  if (item && item !== last) setLast(item)
  return last ? <NudgeFor item={last} open={!!item} onClose={onClose} /> : null
}

function NudgeFor({ item, open, onClose }: { item: Item; open: boolean; onClose: () => void }) {
  const person = useData<Person>(`/api/person/${item.person_id}`).data
  const phone = waNumber(person)
  const onWhatsApp = !!person?.handles.some((h) => h.network === 'whatsapp')
  return (
    <NudgeSheet open={open} item={item} whatsapp={onWhatsApp} onClose={onClose}
                onShare={(text) => share(text, onClose)}
                onWhatsApp={(text) => {
                  onClose()
                  // no WhatsApp on this phone (or the web build): the words still go somewhere useful
                  Linking.openURL(waLink(phone, text)).catch(() => share(text))
                }} />
  )
}
