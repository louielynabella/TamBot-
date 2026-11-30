import DoseChip from '../../atoms/DoseChip.jsx'
import StatusChip from '../../atoms/StatusChip.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

/** Voice is never trusted blindly: staff confirm the match, and a sound-alike is flagged. */
export default function VoiceConfirmModal({ open, heard, medicine, soundsLike, strings, onRetry, onConfirm }) {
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
      {medicine && (
        <div className="voice-match">
          <p className="voice-match__name">{medicine.name}</p>
          <DoseChip strength={medicine.strength} form={medicine.form} size="m" />
          {soundsLike && <StatusChip status="lookalike" size="m" label={strings.soundsLike(soundsLike.name)} />}
        </div>
      )}
    </Modal>
  )
}
