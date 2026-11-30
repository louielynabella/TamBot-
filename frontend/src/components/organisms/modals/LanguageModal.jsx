import ChoiceRow from '../../molecules/ChoiceRow.jsx'
import Modal from '../Modal.jsx'

/** languages: [{ code, name, native }] */
export default function LanguageModal({ open, languages, value, strings, doneLabel, onChange, onDone }) {
  return (
    <Modal
      open={open}
      tone="neutral"
      icon="globe"
      title={strings.title}
      width="s"
      onDismiss={onDone}
      actions={[{ label: doneLabel, variant: 'primary', onClick: onDone }]}
    >
      <div role="radiogroup" aria-label={strings.title} className="modal-stack">
        {languages.map((lang) => (
          <ChoiceRow
            key={lang.code}
            title={lang.name}
            subtitle={lang.native}
            selected={lang.code === value}
            onSelect={() => onChange(lang.code)}
          />
        ))}
      </div>
    </Modal>
  )
}
