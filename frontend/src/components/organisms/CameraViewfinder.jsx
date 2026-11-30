import IndexBadge from '../atoms/IndexBadge.jsx'
import './CameraViewfinder.css'

/**
 * Camera view with a numbered box per detected package (design/07).
 * slots: [{ number, status, label, box: { x, y, w, h } }] with box in % of the frame.
 * `children` is where the live <video> goes once the scanner service is real.
 */
export default function CameraViewfinder({ slots = [], hint, children }) {
  return (
    <div className="viewfinder">
      <div className="viewfinder__feed">{children}</div>
      <span className="viewfinder__corner viewfinder__corner--tl" />
      <span className="viewfinder__corner viewfinder__corner--tr" />
      <span className="viewfinder__corner viewfinder__corner--bl" />
      <span className="viewfinder__corner viewfinder__corner--br" />
      {slots.map((slot) => (
        <div
          key={slot.number}
          className={`viewfinder__slot viewfinder__slot--${slot.status}`}
          style={{ left: `${slot.box.x}%`, top: `${slot.box.y}%`, width: `${slot.box.w}%`, height: `${slot.box.h}%` }}
        >
          <span className="viewfinder__badge">
            <IndexBadge number={slot.number} tone={slot.status} size="s" />
          </span>
          {slot.label && <span className="viewfinder__label">{slot.label}</span>}
        </div>
      ))}
      {hint && <p className="viewfinder__hint">{hint}</p>}
    </div>
  )
}
