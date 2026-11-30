import './IndexBadge.css'

/** Numbered circle linking a result card to its slot in the viewfinder. tone follows status. */
export default function IndexBadge({ number, tone = 'ink', size = 'l' }) {
  return <span className={`index-badge index-badge--${tone} index-badge--${size}`}>{number}</span>
}
