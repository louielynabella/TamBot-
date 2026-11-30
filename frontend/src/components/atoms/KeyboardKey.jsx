import Icon from './Icon.jsx'
import './KeyboardKey.css'

/** width: 1 for letters; larger numbers for Clear / Space / Delete (grid units). */
export default function KeyboardKey({ label, icon, width = 1, onPress, ariaLabel }) {
  return (
    <button
      type="button"
      className="key"
      style={{ '--key-span': width }}
      onClick={onPress}
      aria-label={ariaLabel}
    >
      {icon && <Icon name={icon} size={22} />}
      {label}
    </button>
  )
}
