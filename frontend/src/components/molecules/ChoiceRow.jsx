import Icon from '../atoms/Icon.jsx'
import './ChoiceRow.css'

/** Single-choice row (language picker). Behaves as a radio inside a radiogroup. */
export default function ChoiceRow({ title, subtitle, selected, onSelect }) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      className={`choice-row ${selected ? 'choice-row--selected' : ''}`}
      onClick={onSelect}
    >
      <span className="choice-row__text">
        <span className="choice-row__title">{title}</span>
        {subtitle && <span className="choice-row__subtitle">{subtitle}</span>}
      </span>
      <span className="choice-row__mark" aria-hidden="true">
        {selected && <Icon name="tick" size={18} />}
      </span>
    </button>
  )
}
