import { forwardRef } from 'react'
import Icon from './Icon.jsx'
import './Input.css'

/**
 * size: l (kiosk, Atkinson so medicine names stay legible) | m (admin)
 * `invalid` draws the error border; the message itself lives in FormField or the page.
 */
const Input = forwardRef(function Input(
  { size = 'l', icon, invalid = false, className = '', ...rest },
  ref,
) {
  return (
    <span className={`input input--${size} ${invalid ? 'input--error' : ''} ${className}`}>
      {icon && <Icon name={icon} size={size === 'l' ? 28 : 18} className="input__icon" />}
      <input ref={ref} className="input__field" aria-invalid={invalid || undefined} {...rest} />
    </span>
  )
})

export default Input
