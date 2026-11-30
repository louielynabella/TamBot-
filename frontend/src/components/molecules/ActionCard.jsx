import Icon from '../atoms/Icon.jsx'
import './ActionCard.css'

/**
 * Big tappable entry point (Home: Scan / Search / Ask; Welcome: language choices).
 * variant: primary | secondary · size: l (with icon disc) | s (compact)
 */
export default function ActionCard({ variant = 'secondary', size = 'l', icon, title, subtitle, onClick, className = '' }) {
  return (
    <button type="button" className={`action-card action-card--${variant} action-card--${size} ${className}`} onClick={onClick}>
      {icon && (
        <span className="action-card__icon">
          <Icon name={icon} size={36} />
        </span>
      )}
      <Icon name="next" size={28} className="action-card__chevron" />
      <span className="action-card__text">
        <span className="action-card__title">{title}</span>
        {subtitle && <span className="action-card__subtitle">{subtitle}</span>}
      </span>
    </button>
  )
}
