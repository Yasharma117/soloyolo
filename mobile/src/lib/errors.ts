// What a failed load says. The demo never talks to your Mac, so it never blames it; a thing that isn't there says so.

/** Thrown when what was asked for doesn't exist (a 404 from soloyolo, or a person the demo doesn't have). */
export class NotFound extends Error {
  constructor(what = 'Not found') {
    super(what)
    this.name = 'NotFound'
  }
}

/** The body of an InlineError for a load that failed, by where the app gets its data. */
export function failBody(mode: 'checking' | 'live' | 'demo', extra = ''): string {
  return mode === 'live'
    ? `soloyolo on your Mac didn’t answer. Check it’s running${extra}, then try again.`
    : 'This part of the app didn’t load. Try again, and if it keeps failing, close and reopen soloyolo.'
}
