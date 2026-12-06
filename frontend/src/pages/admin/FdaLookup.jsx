import { useEffect, useState } from 'react'
import Button from '../../components/atoms/Button.jsx'
import FormField from '../../components/molecules/FormField.jsx'
import { searchFdaProducts } from '../../services/api.js'

/**
 * Search the Philippine FDA reference list and pick a product to fill in the "Add medicine"
 * form. onPick(product) gets { registrationNumber, generic, brand, strength, form, ... }.
 */
export default function FdaLookup({ strings, onPick }) {
  const [query, setQuery] = useState('')
  // Results are tied to the query they answer, so a slow old reply can't replace a newer one.
  const [found, setFound] = useState({ query: '', loaded: true, results: [], failed: false })

  useEffect(() => {
    const q = query.trim()
    if (q.length < 2) return
    let current = true
    // Wait until typing pauses (250 ms) so each keystroke doesn't send a search.
    const timer = setTimeout(() => {
      searchFdaProducts(q)
        .then((r) => current && setFound({ query: q, loaded: r.loaded, results: r.results, failed: false }))
        .catch(() => current && setFound({ query: q, loaded: true, results: [], failed: true }))
    }, 250)
    return () => {
      current = false
      clearTimeout(timer)
    }
  }, [query])

  const q = query.trim()
  const shown = found.query === q && q.length >= 2 // hide results that belong to an older query
  let message = null
  if (!found.loaded) message = strings.notLoaded // shown as soon as one search reveals it
  else if (shown && found.failed) message = strings.failed
  else if (shown && found.results.length === 0) message = strings.noMatch

  return (
    <div className="med-form__list">
      <FormField
        label={strings.label}
        hint={strings.hint}
        type="search"
        placeholder={strings.placeholder}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        // Enter would submit (save) the whole medicine form; here it only means "search".
        onKeyDown={(e) => e.key === 'Enter' && e.preventDefault()}
        maxLength={100}
      />
      {message && <p className="med-form__empty">{message}</p>}
      {shown &&
        found.results.map((p) => {
          const name = p.brand ? `${p.brand} (${p.generic})` : p.generic
          return (
            <div key={p.registrationNumber} className="med-form__row">
              <span className="med-form__row-name">
                <span className="records__name">{name}</span> {[p.strength, p.form].filter(Boolean).join(' · ')}
                <br />
                <span className="med-form__empty">
                  {[strings.regNo(p.registrationNumber), p.classification, p.expired && strings.expired].filter(Boolean).join(' · ')}
                </span>
              </span>
              <Button variant="secondary" size="s" icon="plus" aria-label={strings.useLabel(name)} onClick={() => onPick(p)}>
                {strings.use}
              </Button>
            </div>
          )
        })}
    </div>
  )
}
