import './Chips.css'

/** Strength and form, e.g. "5 mg · Tablet". */
export default function DoseChip({ strength, form, size = 'l' }) {
  return (
    <span className={`chip chip--dose chip--${size}`}>
      {[strength, form].filter(Boolean).join(' · ')}
    </span>
  )
}
