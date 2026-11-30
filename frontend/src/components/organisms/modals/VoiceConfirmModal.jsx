import DoseChip from '../../atoms/DoseChip.jsx'
import StatusChip from '../../atoms/StatusChip.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

/**
 * Voice is never trusted blindly: staff confirm the match, and a sound-alike is flagged (design/08).
 * Without a medicine it explains what went wrong instead (nothing heard, not understood, mic
 * missing...): `title` + `message`, with Close and Try again.
 */
export default function VoiceConfirmModal({ open, heard, medicine, soundsLike, title, message, strings, closeLabel, onRetry, onConfirm, onClose }) {
  if (!medicine) {
    return (
      <Modal
        open={open}
        tone="info"
        icon="mic"
        title={title}
        description={message ?? (heard ? `“${heard}”` : undefined)}
        onDismiss={onClose}
        actions={[
          { label: closeLabel, variant: 'ghost', onClick: onClose },
          { label: strings.retry, variant: 'primary', icon: 'mic', onClick: onRetry },
        ]}
      />
    )
  }
  return (
    <Modal
      open={open}
      title={strings.title}
      description={heard ? `“${heard}”` : undefined}
      actions={[
        { label: strings.retry, variant: 'ghost', icon: 'mic', onClick: onRetry },
        { label: strings.confirm, variant: 'primary', icon: 'tick', onClick: onConfirm },
      ]}
    >
      <div className="voice-match">
        <p className="voice-match__name">{medicine.name}</p>
        <DoseChip strength={medicine.strength} form={medicine.form} size="m" />
        {soundsLike && <StatusChip status="lookalike" size="m" label={strings.soundsLike(soundsLike.name)} />}
      </div>
    </Modal>
  )
}
