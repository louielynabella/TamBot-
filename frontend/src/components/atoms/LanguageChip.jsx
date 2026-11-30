import Icon from './Icon.jsx'
import './Chips.css'

/** Shows the current language code; tapping it opens the language picker. */
export default function LanguageChip({ code, label, onClick }) {
  return (
    <button type="button" className="chip chip--language" onClick={onClick} aria-label={label}>
      <Icon name="globe" size={20} />
      {code}
    </button>
  )
}
