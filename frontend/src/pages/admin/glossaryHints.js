// Word-list hints for the Filipino / Cebuano text (backend/app/glossary.py has the same rules).

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/** Whole words, any case, flexible spaces, plural "s" allowed: "Side  effects" matches "side effect". */
const phrase = (p) => new RegExp(`(?<![\\w-])${p.split(/\s+/).map(escape).join('\\s+')}s?(?![\\w-])`, 'i')

/**
 * [English term, agreed word] pairs that `english` uses but `translated` doesn't, e.g.
 * [['after meals', 'pagkatapos kumain']]. A hint, not an error: the sentence may say it another way.
 */
export function missingTerms(terms, english, translated, lang) {
  return terms.filter((t) => phrase(t.en).test(english) && !phrase(t[lang]).test(translated)).map((t) => [t.en, t[lang]])
}
