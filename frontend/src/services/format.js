// Date helpers. The API sends ISO strings; screens show them in a short, readable form.

/** "2026-11-12" -> "12 Nov 2026". Day-month order is what Philippine hospital staff expect. */
export function formatDate(iso, locale = 'en-GB') {
  if (!iso) return null
  // Date-only strings are parsed as UTC midnight; format in UTC too so the day never shifts.
  return new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).format(
    new Date(iso),
  )
}

const UNITS = [
  ['day', 86400],
  ['hour', 3600],
  ['minute', 60],
]

/** ISO timestamp -> "2 hours ago" / "just now". */
export function timeAgo(iso, locale = 'en') {
  if (!iso) return null
  const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000)
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: 'auto' })
  for (const [unit, size] of UNITS) {
    if (seconds >= size) return rtf.format(-Math.floor(seconds / size), unit)
  }
  return rtf.format(0, 'second') // "now"
}
