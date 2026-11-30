import Icon from './Icon.jsx'
import './Toggle.css'

export default function Checkbox({ checked, onChange, label, disabled }) {
  return (
    <label className="checkbox">
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span className="checkbox__box" aria-hidden="true">
        {checked && <Icon name="tick" size={16} />}
      </span>
      <span>{label}</span>
    </label>
  )
}
