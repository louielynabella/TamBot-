import './Tabs.css'

/**
 * Pill tab bar. size: l (kiosk) | s (admin segmented filter).
 * tabs: [{ id, label }] · Controlled via `value` + `onChange`.
 */
export default function Tabs({ tabs, value, onChange, size = 'l', label }) {
  return (
    <div className={`tabs tabs--${size}`} role="tablist" aria-label={label}>
      {tabs.map((tab) => (
        <button
          key={tab.id}
          type="button"
          role="tab"
          id={`tab-${tab.id}`}
          aria-selected={tab.id === value}
          aria-controls={`panel-${tab.id}`}
          className="tabs__tab"
          onClick={() => onChange(tab.id)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}
