import ceb from './ceb.js'
import en from './en.js'
import fil from './fil.js'

export const LANGUAGES = [
  { code: 'en', short: 'EN', name: 'English', native: 'English', start: 'Start' },
  { code: 'fil', short: 'FIL', name: 'Filipino', native: 'Tagalog', start: 'Magsimula' },
  { code: 'ceb', short: 'CEB', name: 'Cebuano', native: 'Bisaya', start: 'Magsugod' },
]

// Kiosk screen text only. Medicine text comes from the record Pharmacy enters, per language.
// TODO(i18n): fil.js and ceb.js are drafts, to be checked by native speakers.
const TABLES = { en, fil, ceb }

/** `extra` over `base`, key by key: a string missing from a translation is shown in English. */
function merge(base, extra) {
  if (!extra) return base
  const out = { ...base }
  for (const [key, value] of Object.entries(extra)) {
    const isTable = value && typeof value === 'object' && !Array.isArray(value)
    out[key] = isTable ? merge(base[key] ?? {}, value) : value
  }
  return out
}

const MERGED = Object.fromEntries(Object.entries(TABLES).map(([code, table]) => [code, merge(en, table)]))

export function getStrings(code) {
  return MERGED[code] ?? en
}
