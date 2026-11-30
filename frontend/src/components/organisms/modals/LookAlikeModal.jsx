import Icon from '../../atoms/Icon.jsx'
import CompareCard from '../../molecules/CompareCard.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

const detail = (m) => `${m.strength} · ${m.form}`

/** Safety stop: staff must confirm they checked the package. No tap-outside close. */
export default function LookAlikeModal({ open, scanned, confuseWith, strings, cancelLabel, onCancel, onConfirm }) {
  return (
    <Modal
      open={open}
      tone="warning"
      icon="warning"
      title={strings.title}
      description={strings.description}
      width="l"
      actions={[
        { label: cancelLabel, variant: 'ghost', onClick: onCancel },
        { label: strings.confirm, variant: 'primary', icon: 'tick', onClick: onConfirm },
      ]}
    >
      {scanned && confuseWith && (
        <div className="compare-pair">
          <CompareCard tone="scanned" caption={strings.scanned} name={scanned.name} detail={detail(scanned)} />
          <span className="compare-pair__swap" aria-hidden="true">
            <Icon name="swap" size={20} />
          </span>
          <CompareCard tone="confuse" caption={strings.confuse} name={confuseWith.name} detail={detail(confuseWith)} />
        </div>
      )}
    </Modal>
  )
}
