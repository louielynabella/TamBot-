import Icon from '../atoms/Icon.jsx'
import './AdminMolecules.css'

/** Admin summary number, e.g. "Medicine records · 248 · 231 verified · 17 draft". */
export default function StatCard({ icon, label, value, note }) {
  return (
    <section className="stat-card">
      <div className="stat-card__head">
        <span className="stat-card__icon">
          <Icon name={icon} size={20} />
        </span>
        <div>
          <p className="stat-card__label">{label}</p>
          <p className="stat-card__value">{value}</p>
        </div>
      </div>
      {note && <p className="stat-card__note">{note}</p>}
    </section>
  )
}
