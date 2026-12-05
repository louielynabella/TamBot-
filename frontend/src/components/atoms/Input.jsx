import { forwardRef } from 'react'
import Icon from './Icon.jsx'
import './Input.css'

/**
 * size: l (kiosk, Atkinson so medicine names stay legible) | m (admin)
 * as: input | textarea | select. Same frame and states for all three, so forms look consistent.
 * `invalid` draws the error border; the message itself lives in FormField or the page.
 * `state` ('hover' | 'focus') pins a state for display only (component gallery); screens never pass it.
 */
const Input = forwardRef(function Input(
  { size = 'l', as: Field = 'input', icon, invalid = false, state, className = '', ...rest },
  ref,
) {
  return (
    <span className={`input input--${size} input--${Field} ${invalid ? 'input--error' : ''} ${state ? `is-${state}` : ''} ${className}`}>
      {icon && <Icon name={icon} size={size === 'l' ? 30 : 18} className="input__icon" />}
      <Field ref={ref} className="input__field" aria-invalid={invalid || undefined} {...rest} />
    </span>
  )
})

export default Input
