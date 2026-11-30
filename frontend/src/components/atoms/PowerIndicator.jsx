import Icon from './Icon.jsx'
import './Chips.css'
import { powerLevel } from './power.js'

/** `pluggedInLabel` is the word shown on mains power (translated by the caller). */
export default function PowerIndicator({ pluggedIn, percent, pluggedInLabel, label }) {
  const level = powerLevel({ pluggedIn, percent })
  const icon = level === 'mains' ? 'plug' : level === 'battery' ? 'battery' : 'batteryLow'
  const tone = level === 'low' || level === 'critical' ? `chip--power-${level}` : ''
  return (
    <span className={`chip chip--m chip--power ${tone}`} role="status" aria-label={label}>
      <Icon name={icon} size={20} />
      {level === 'mains' ? pluggedInLabel : `${percent}%`}
    </span>
  )
}
