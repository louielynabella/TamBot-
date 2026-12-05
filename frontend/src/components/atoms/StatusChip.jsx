import Icon from './Icon.jsx'
import './Chips.css'

const STATUS_ICON = { verified: 'check', lookalike: 'warning', notfound: 'error', info: 'info', scanning: null }
const ICON_SIZE = { l: 22, m: 18, s: 14 }

/** status: verified | lookalike | notfound | info | scanning · size: l | m | s */
export default function StatusChip({ status, size = 'm', label }) {
  const icon = STATUS_ICON[status]
  return (
    <span className={`chip chip--status chip--${size} chip--${status}`}>
      {icon && <Icon name={icon} size={ICON_SIZE[size]} />}
      {label}
    </span>
  )
}
