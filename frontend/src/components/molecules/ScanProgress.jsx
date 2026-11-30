import './ScanProgress.css'

/** "3 · medicines found" plus one dot per slot, so staff see how many more fit. */
export default function ScanProgress({ found, max, label, hint }) {
  return (
    <div className="scan-progress" aria-live="polite">
      <p className="scan-progress__count">{found}</p>
      <p className="scan-progress__label">{label}</p>
      <div className="scan-progress__dots" aria-hidden="true">
        {Array.from({ length: max }, (_, i) => (
          <span key={i} className={`scan-progress__dot ${i < found ? 'scan-progress__dot--on' : ''}`} />
        ))}
      </div>
      {hint && <p className="scan-progress__hint">{hint}</p>}
    </div>
  )
}
