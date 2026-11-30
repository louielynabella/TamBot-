import Modal from '../Modal.jsx'
import './modals.css'

/** Idle check. The countdown itself is owned by the layout; this only shows it. */
export default function StillThereModal({ open, secondsLeft, totalSeconds, strings, onFinish, onStay }) {
  const visual = (
    <div className="countdown" style={{ '--progress': secondsLeft / totalSeconds }} aria-live="polite">
      <span className="countdown__number">{secondsLeft}</span>
    </div>
  )
  return (
    <Modal
      open={open}
      layout="center"
      width="s"
      visual={visual}
      title={strings.title}
      description={strings.description}
      onDismiss={onStay}
      actions={[
        { label: strings.finish, variant: 'ghost', onClick: onFinish },
        { label: strings.stay, variant: 'primary', onClick: onStay },
      ]}
    />
  )
}
