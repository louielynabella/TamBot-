import Button from '../atoms/Button.jsx'
import DoseChip from '../atoms/DoseChip.jsx'
import IndexBadge from '../atoms/IndexBadge.jsx'
import StatusChip from '../atoms/StatusChip.jsx'
import './ResultCard.css'

/**
 * One scanned package. status: verified | lookalike | notfound.
 * For notfound pass `name` = "Not registered" (translated) and `code` = the barcode read.
 */
export default function ResultCard({ number, status, statusLabel, name, strength, form, code, openLabel, onOpen }) {
  return (
    <article className={`result-card result-card--${status}`}>
      <header className="result-card__head">
        <IndexBadge number={number} />
        <StatusChip status={status} label={statusLabel} size="m" />
      </header>
      <h3 className="result-card__name">{name}</h3>
      {strength && <DoseChip strength={strength} form={form} size="m" />}
      {code && <p className="result-card__code">{code}</p>}
      <Button
        variant="secondary"
        size="m"
        icon="next"
        iconOnly
        label={openLabel}
        className="result-card__open"
        onClick={onOpen}
      />
    </article>
  )
}
