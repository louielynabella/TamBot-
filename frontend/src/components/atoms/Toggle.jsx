import './Toggle.css'

/** Switch with a visible label (admin: "Shown on kiosk" / "Hidden"). */
export default function Toggle({ checked, onChange, label, disabled }) {
  return (
    <label className="toggle">
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span className="toggle__track" aria-hidden="true" />
      <span>{label}</span>
    </label>
  )
}
