import Icon from '../../atoms/Icon.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

const BARS = 9

export default function VoiceListeningModal({ open, strings, cancelLabel, onCancel }) {
  const visual = (
    <div className="listening" aria-hidden="true">
      <span className="listening__halo">
        <span className="listening__mic">
          <Icon name="mic" size={40} />
        </span>
      </span>
      <span className="listening__wave">
        {Array.from({ length: BARS }, (_, i) => (
          <span key={i} style={{ '--i': i }} />
        ))}
      </span>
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
      onDismiss={onCancel}
      actions={[{ label: cancelLabel, variant: 'ghost', icon: 'x', onClick: onCancel }]}
    />
  )
}
