import { useState } from 'react'
import Button from '../../components/atoms/Button.jsx'
import Input from '../../components/atoms/Input.jsx'

/**
 * Pick which medicines this one can be confused with, and how (look / sound / both).
 * value: [{ id, kind, name, strength, form }] · candidates: other records matching `query`.
 */
export default function LookAlikeEditor({ value, candidates, query, onQuery, strings, error, onChange }) {
  const [pick, setPick] = useState('')
  const taken = new Set(value.map((v) => v.id))
  const options = candidates.filter((c) => !taken.has(c.id))

  const add = () => {
    const m = options.find((c) => String(c.id) === pick)
    if (!m) return
    onChange([...value, { id: m.id, kind: 'look', name: m.name, strength: m.strength, form: m.form }])
    setPick('')
  }

  const setKind = (id, kind) => onChange(value.map((v) => (v.id === id ? { ...v, kind } : v)))

  return (
    <div className="med-form__list">
      {value.length === 0 && <p className="med-form__empty">{strings.lookAlikeEmpty}</p>}
      {value.map((v) => (
        <div key={v.id} className="med-form__row">
          <span className="med-form__row-name">
            <span className="records__name">{v.name}</span> {v.strength} · {v.form}
          </span>
          <Input as="select" size="m" aria-label={`${strings.lookAlikeKind}: ${v.name}`} value={v.kind} onChange={(e) => setKind(v.id, e.target.value)}>
            {Object.entries(strings.kinds).map(([kind, label]) => (
              <option key={kind} value={kind}>
                {label}
              </option>
            ))}
          </Input>
          <Button variant="text" size="s" icon="x" iconOnly label={strings.lookAlikeRemove(v.name)} onClick={() => onChange(value.filter((x) => x.id !== v.id))} />
        </div>
      ))}
      <div className="med-form__row">
        <Input
          size="m"
          type="search"
          icon="search"
          aria-label={strings.lookAlikeSearch}
          placeholder={strings.lookAlikeSearch}
          value={query}
          onChange={(e) => {
            onQuery(e.target.value)
            setPick('')
          }}
          onKeyDown={(e) => e.key === 'Enter' && e.preventDefault()} // Enter would save the whole form
          maxLength={100}
        />
        <Input as="select" size="m" aria-label={strings.lookAlikePick} value={pick} invalid={Boolean(error)} onChange={(e) => setPick(e.target.value)}>
          <option value="">{strings.lookAlikePick}</option>
          {options.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} {c.strength} · {c.form}
            </option>
          ))}
        </Input>
        <Button variant="secondary" size="s" icon="plus" disabled={!options.some((c) => String(c.id) === pick)} onClick={add}>
          {strings.lookAlikeAdd}
        </Button>
      </div>
      {error && <p className="form-field__error">{error}</p>}
    </div>
  )
}
