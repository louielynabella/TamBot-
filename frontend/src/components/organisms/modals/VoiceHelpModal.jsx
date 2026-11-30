import Modal from '../Modal.jsx'
import './modals.css'

/** "help" voice command: what nurses can say. No mockup: built from Modal and a simple list. */
export default function VoiceHelpModal({ open, strings, okLabel, onOk }) {
  return (
    <Modal open={open} tone="info" icon="mic" title={strings.title} description={strings.description} onDismiss={onOk} actions={[{ label: okLabel, variant: 'primary', onClick: onOk }]}>
      <dl className="voice-help">
        {strings.commands.map(([say, does]) => (
          <div key={say} className="voice-help__row">
            <dt className="voice-help__say">{say}</dt>
            <dd className="voice-help__does">{does}</dd>
          </div>
        ))}
      </dl>
    </Modal>
  )
}
