import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Input from '../../components/atoms/Input.jsx'
import SearchResultRow from '../../components/molecules/SearchResultRow.jsx'
import OnScreenKeyboard from '../../components/organisms/OnScreenKeyboard.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { searchMedicines } from '../../services/api.js'
import './personnel.css'

// Below this many letters an empty result is normal typing, not a spelling problem.
const MIN_QUERY_FOR_ERROR = 3

export default function SearchPage() {
  const navigate = useNavigate()
  const { t } = useKiosk()
  const [query, setQuery] = useState('')
  const [matches, setMatches] = useState([])

  useEffect(() => {
    let current = true
    searchMedicines(query).then((rows) => current && setMatches(rows))
    return () => {
      current = false
    }
  }, [query])

  const noMatch = query.trim().length >= MIN_QUERY_FOR_ERROR && matches.length === 0

  return (
    <div className="search">
      <div className="kiosk-page search__body">
        <div>
          <Input
            icon="search"
            value={query}
            placeholder={t.search.placeholder}
            aria-label={t.search.placeholder}
            invalid={noMatch}
            // inputMode none: use the on-screen keyboard, not the OS one, on the Pi touchscreen
            inputMode="none"
            onChange={(e) => setQuery(e.target.value)}
            autoFocus
          />
          {noMatch && <p className="search__error" role="alert">{t.search.noMatch}</p>}
        </div>
        {query && !noMatch && <p className="t-p-xs t-secondary">{t.search.matches(matches.length)}</p>}
        <div className="search__list">
          {matches.map((m) => (
            <SearchResultRow
              key={m.id}
              name={m.name}
              detail={`${m.strength} · ${m.form}`}
              chip={m.kioskStatus === 'lookalike' ? { status: 'lookalike', label: t.status.lookalike } : null}
              onSelect={() => navigate(`/personnel/medicine/${m.id}`, { state: { from: 'search' } })}
            />
          ))}
        </div>
      </div>
      <OnScreenKeyboard
        labels={{ group: t.common.keyboard, ...t.search.keys }}
        onKey={(ch) => setQuery((q) => q + ch)}
        onSpace={() => setQuery((q) => q + ' ')}
        onDelete={() => setQuery((q) => q.slice(0, -1))}
        onClear={() => setQuery('')}
      />
    </div>
  )
}
