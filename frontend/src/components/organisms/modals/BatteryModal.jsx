import Mascot from '../../atoms/Mascot.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

export default function BatteryModal({ open, percent, minutesLeft, strings, okLabel, onOk }) {
  return (
    <Modal
      open={open}
      tone="error"
      icon="batteryLow"
      title={strings.title}
      description={strings.status(percent, minutesLeft)}
      descriptionTone="error"
      actions={[{ label: okLabel, variant: 'primary', onClick: onOk }]}
    >
      <div className="mascot-note">
        <Mascot pose="lowBattery" size={96} />
        <p>{strings.body}</p>
      </div>
    </Modal>
  )
}
