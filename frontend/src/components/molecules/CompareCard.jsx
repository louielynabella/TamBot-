import './CompareCard.css'

/** One side of the look-alike comparison. tone: scanned (teal) | confuse (warning). */
export default function CompareCard({ tone, caption, name, detail }) {
  return (
    <div className={`compare-card compare-card--${tone}`}>
      <p className="compare-card__caption t-caps">{caption}</p>
      <p className="compare-card__name">{name}</p>
      <p className="compare-card__detail">{detail}</p>
    </div>
  )
}
