import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import Mascot from '../../components/atoms/Mascot.jsx'
import PowerIndicator from '../../components/atoms/PowerIndicator.jsx'
import ThemeToggle from '../../components/atoms/ThemeToggle.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import './personnel.css'

// Clock uses the device locale; the Pi is set to Asia/Manila.
const timeFormat = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', hour12: false })
const dateFormat = new Intl.DateTimeFormat(undefined, { weekday: 'long', day: 'numeric', month: 'long' })

export default function SleepPage() {
  const navigate = useNavigate()
  const { t, power } = useKiosk()
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 15_000)
    return () => clearInterval(id)
  }, [])

  const wake = () => navigate('/personnel/welcome')

  return (
    // The whole screen is the wake target; the button is there for keyboard and screen-reader users.
    <div className="sleep" onClick={wake}>
      <div className="sleep__bar">
        <span className="sleep__brand">{t.brand}</span>
        <div className="sleep__tools">
          {/* Stops the tap here so switching the theme doesn't wake the kiosk */}
          <span onClick={(e) => e.stopPropagation()}>
            <ThemeToggle labels={{ light: t.common.lightMode, dark: t.common.darkMode }} />
          </span>
          <PowerIndicator pluggedIn={power.pluggedIn} percent={power.percent} pluggedInLabel={t.common.pluggedIn} label={t.common.battery(power.percent)} />
        </div>
      </div>
      <p className="sleep__time">{timeFormat.format(now)}</p>
      <p className="sleep__date">{dateFormat.format(now)}</p>
      <div className="sleep__mascot">
        <Mascot pose="sleeping" size={220} />
      </div>
      {/* No onClick: its click bubbles to the screen-wide handler above */}
      <Button variant="primary" size="xl" className="sleep__start">
        {t.sleep.start}
      </Button>
      <p className="sleep__others">{t.sleep.startOthers}</p>
    </div>
  )
}
