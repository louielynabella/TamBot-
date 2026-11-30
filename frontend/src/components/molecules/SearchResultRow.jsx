import Icon from '../atoms/Icon.jsx'
import StatusChip from '../atoms/StatusChip.jsx'
import './SearchResultRow.css'

/** Tappable search match. `chip` is optional: { status, label }. */
export default function SearchResultRow({ name, detail, chip, onSelect }) {
  return (
    <button type="button" className="search-row" onClick={onSelect}>
      <span className="search-row__text">
        <span className="search-row__name">{name}</span>
        <span className="search-row__detail">{detail}</span>
      </span>
      {chip && <StatusChip status={chip.status} label={chip.label} size="s" />}
      <Icon name="next" size={28} />
    </button>
  )
}
