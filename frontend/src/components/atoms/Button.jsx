import Icon from './Icon.jsx'
import './Button.css'

const ICON_SIZE = { xl: 32, l: 28, m: 24, s: 20 }

/**
 * variant: primary | secondary | ghost | text | danger
 * size:    xl (80) | l (64, kiosk) | m (48) | s (40, admin)
 * Pass `iconOnly` with `label` for square icon buttons; the label becomes aria-label.
 */
export default function Button({
  variant = 'primary',
  size = 'l',
  icon,
  iconOnly = false,
  fullWidth = false,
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
