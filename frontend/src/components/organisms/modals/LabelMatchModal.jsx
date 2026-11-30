import SearchResultRow from '../../molecules/SearchResultRow.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

/**
 * "Read label" (OCR) on the scan screen. No mockup: built from Modal + SearchResultRow.
 * step: reading | results | empty (no name recognised) | error (message = why)
 * matches: [{ medicine, confidence 0-1 }] best first. They are only suggestions: staff pick one.
 */
export default function LabelMatchModal({ open, step, matches = [], message, strings, lookAlikeLabel, cancelLabel, onPick, onRetry, onCancel }) {
  const retry = { label: strings.retry, variant: 'secondary', icon: 'repeat', onClick: onRetry }
  const cancel = { label: cancelLabel, variant: 'ghost', onClick: onCancel }

  const byStep = {
    reading: { tone: 'info', icon: 'eye', title: strings.reading, description: strings.readingHint, actions: [cancel] },
    results: { tone: 'warning', icon: 'warning', title: strings.title, description: strings.checkBox, actions: [cancel, retry] },
    empty: { tone: 'error', icon: 'error', title: strings.noMatch, description: strings.noMatchHint, actions: [cancel, retry] },
    error: { tone: 'error', icon: 'error', title: strings.failed, description: message, actions: [cancel, retry] },
  }
  const view = byStep[step] ?? byStep.reading

  return (
    <Modal open={open} tone={view.tone} icon={view.icon} title={view.title} description={view.description} width="l" actions={view.actions}>
      {step === 'results' && (
        <div className="label-matches">
          {matches.map(({ medicine: m, confidence }) => (
            <SearchResultRow
              key={m.id}
              name={m.name}
              detail={`${m.strength} · ${m.form} · ${strings.score(Math.round(confidence * 100))}`}
              chip={m.kioskStatus === 'lookalike' ? { status: 'lookalike', label: lookAlikeLabel } : null}
              onSelect={() => onPick(m)}
            />
          ))}
        </div>
      )}
    </Modal>
  )
}
