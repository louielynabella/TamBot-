import { useState } from 'react'
import Checkbox from '../../atoms/Checkbox.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

/** Admin. Delete stays disabled until the admin ticks the consequence box. */
export default function DeleteRecordModal({ open, recordName, codeCount, strings, cancelLabel, onCancel, onDelete }) {
  const [confirmed, setConfirmed] = useState(false)

  // Reset the tick every time the modal closes, so a second delete needs a fresh confirmation.
  const close = (fn) => () => {
    setConfirmed(false)
    fn()
  }

  return (
    <Modal
      open={open}
      size="admin"
      width="s"
      tone="error"
      icon="trash"
      title={strings.title}
      description={recordName}
      onDismiss={close(onCancel)}
      actions={[
        { label: cancelLabel, variant: 'ghost', onClick: close(onCancel) },
        { label: strings.delete, variant: 'danger', icon: 'trash', disabled: !confirmed, onClick: close(onDelete) },
      ]}
    >
      <p className="modal-body-text">{strings.body(codeCount)}</p>
      <Checkbox checked={confirmed} onChange={setConfirmed} label={strings.confirmCheck} />
    </Modal>
  )
}
