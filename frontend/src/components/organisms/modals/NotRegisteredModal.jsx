import Icon from '../../atoms/Icon.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

export default function NotRegisteredModal({ open, slot, code, strings, okLabel, onSearch, onOk }) {
  return (
    <Modal
      open={open}
      tone="error"
      icon="error"
      title={strings.title}
      description={strings.description}
      actions={[
        { label: strings.search, variant: 'secondary', icon: 'search', onClick: onSearch },
        { label: okLabel, variant: 'primary', onClick: onOk },
      ]}
    >
      <div className="code-box">
        <p className="t-caps code-box__caption">{strings.codeRead(slot)}</p>
        <p className="code-box__code">{code}</p>
      </div>
      <p className="modal-note">
        <Icon name="info" size={20} />
        {strings.advice}
      </p>
    </Modal>
  )
}
