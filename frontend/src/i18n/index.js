import en from './en.js'

export const LANGUAGES = [
  { code: 'en', short: 'EN', name: 'English', native: 'English', start: 'Start' },
  { code: 'fil', short: 'FIL', name: 'Filipino', native: 'Tagalog', start: 'Magsimula' },
  { code: 'ceb', short: 'CEB', name: 'Cebuano', native: 'Bisaya', start: 'Magsugod' },
]

// TODO(i18n): add fil.js and ceb.js, written and checked by native speakers with Pharmacy.
// Medical text must not be machine-translated, so until then every language falls back to English.
const TABLES = { en }

export function getStrings(code) {
  return TABLES[code] ?? en
}
