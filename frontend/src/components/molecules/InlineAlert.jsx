import Icon from '../atoms/Icon.jsx'
import './InlineAlert.css'

const TONE_ICON = { warning: 'warning', error: 'error', info: 'info', success: 'check' }

/** tone: warning | error | info | success. Errors and warnings are announced to screen readers. */
export default function InlineAlert({ tone = 'info', title, children, size = 'l' }) {
  const role = tone === 'error' || tone === 'warning' ? 'alert' : 'status'
  return (
    <div className={`alert alert--${tone} alert--${size}`} role={role}>
      <Icon name={TONE_ICON[tone]} size={size === 'l' ? 28 : 20} className="alert__icon" />
      <div>
        <p className="alert__title">{title}</p>
        {children && <div className="alert__body">{children}</div>}
      </div>
    </div>
  )
}
