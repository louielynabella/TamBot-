import Icon from './Icon.jsx'
import './Button.css'

const ICON_SIZE = { xl: 28, l: 24, m: 22, s: 18 }

/**
 * variant: primary | secondary | ghost | text | danger
 * size:    xl (80) | l (64, kiosk) | m (48) | s (40, admin)
 * States come from CSS: hover (mouse only), pressed (:active), disabled (the `disabled` prop).
 * `state` ('hover' | 'pressed') pins a state for display only (component gallery); screens never pass it.
 * Pass `iconOnly` with `label` for square icon buttons; the label becomes aria-label.
 */
export default function Button({
  variant = 'primary',
  size = 'l',
  icon,
  iconOnly = false,
  fullWidth = false,
  state,
  label,
  children,
  type = 'button',
  className = '',
  ...rest
}) {
  const classes = [
    'btn',
    `btn--${variant}`,
    `btn--${size}`,
    iconOnly && 'btn--icon-only',
    fullWidth && 'btn--full',
    state && `is-${state}`,
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <button type={type} className={classes} aria-label={iconOnly ? label : undefined} {...rest}>
      {icon && <Icon name={icon} size={ICON_SIZE[size]} />}
      {!iconOnly && (children ?? label)}
    </button>
  )
}
