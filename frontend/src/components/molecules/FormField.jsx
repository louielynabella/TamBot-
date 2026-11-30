import { useId } from 'react'
import Input from '../atoms/Input.jsx'
import './AdminMolecules.css'

/** Label + Input + hint or error. Extra props go to the input. */
export default function FormField({ label, hint, error, size = 'm', ...inputProps }) {
  const id = useId()
  const messageId = `${id}-msg`
  return (
    <div className="form-field">
      <label htmlFor={id} className="form-field__label">
        {label}
      </label>
      <Input id={id} size={size} invalid={Boolean(error)} aria-describedby={hint || error ? messageId : undefined} {...inputProps} />
      {(error || hint) && (
        <p id={messageId} className={error ? 'form-field__error' : 'form-field__hint'}>
          {error || hint}
        </p>
      )}
    </div>
  )
}
