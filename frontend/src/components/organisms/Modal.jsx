import { useEffect, useId, useRef } from 'react'
import Button from '../atoms/Button.jsx'
import Icon from '../atoms/Icon.jsx'
import './Modal.css'

/**
 * Base modal (design/08). Native <dialog> gives focus trapping and an inert page for free.
 * Safety modals ignore taps outside and Escape: they close only through an action.
 *
 * tone:    info | warning | error | neutral (icon disc colour)
 * layout:  row (icon beside title) | center (icon/visual above title)
 * size:    kiosk (L buttons) | admin (S buttons)
 * actions: [{ label, variant, icon, onClick }], max 2, primary last (on the right)
 */
export default function Modal({
  open,
  tone = 'info',
  icon,
  visual,
  title,
  description,
  descriptionTone,
  layout = 'row',
  size = 'kiosk',
  width = 'm',
  actions = [],
  stackActions = false,
  onDismiss,
  children,
}) {
  const ref = useRef(null)
  const titleId = useId()

  useEffect(() => {
    const dialog = ref.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  const handleCancel = (event) => {
    // Escape: only dismissible modals (with onDismiss) may close this way.
    event.preventDefault()
    onDismiss?.()
  }

  const buttonSize = size === 'kiosk' ? 'l' : 's'

  return (
    <dialog
      ref={ref}
      className={`modal modal--${size} modal--${layout} modal--w-${width}`}
      aria-labelledby={titleId}
      onCancel={handleCancel}
    >
      <header className="modal__head">
        {visual}
        {icon && (
          <span className={`modal__icon modal__icon--${tone}`}>
            <Icon name={icon} size={size === 'kiosk' ? 36 : 22} />
          </span>
        )}
        <div className="modal__titles">
          <h2 id={titleId} className="modal__title">
            {title}
          </h2>
          {description && (
            <p className={`modal__description ${descriptionTone ? `modal__description--${descriptionTone}` : ''}`}>
              {description}
            </p>
          )}
        </div>
      </header>

      {children && <div className="modal__content">{children}</div>}

      {actions.length > 0 && (
        <footer className={`modal__actions ${stackActions || actions.length === 1 ? 'modal__actions--single' : ''}`}>
          {actions.map((action) => (
            <Button
              key={action.label}
              variant={action.variant ?? 'primary'}
              size={buttonSize}
              icon={action.icon}
              fullWidth={size === 'kiosk'}
              disabled={action.disabled}
              onClick={action.onClick}
            >
              {action.label}
            </Button>
          ))}
        </footer>
      )}
    </dialog>
  )
}
