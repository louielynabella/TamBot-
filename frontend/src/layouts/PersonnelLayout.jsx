import { useCallback, useEffect, useMemo, useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'

import { powerLevel } from '../components/atoms/power.js'
import KioskTopBar from '../components/organisms/KioskTopBar.jsx'
import BatteryModal from '../components/organisms/modals/BatteryModal.jsx'
import LanguageModal from '../components/organisms/modals/LanguageModal.jsx'
import StillThereModal from '../components/organisms/modals/StillThereModal.jsx'
import { LANGUAGES, getStrings } from '../i18n/index.js'
import { getPowerStatus } from '../services/api.js'
import { KioskContext } from './KioskContext.jsx'
import useIdleCountdown from './useIdleCountdown.js'
import './PersonnelLayout.css'

const IDLE_SECONDS = 60
const COUNTDOWN_SECONDS = 10
const POWER_POLL_MS = 30_000

// Screens that draw their own full-bleed design without the top bar.
const BARE_SCREENS = new Set(['sleep', 'welcome'])

export default function PersonnelLayout() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const screen = pathname.split('/')[2] ?? ''

  const [language, setLanguage] = useState('en')
  const [languageOpen, setLanguageOpen] = useState(false)
  const [power, setPower] = useState({ pluggedIn: true, percent: 100, minutesLeft: 0 })
  const [batteryDismissed, setBatteryDismissed] = useState(false)
  const t = getStrings(language)

  useEffect(() => {
    const load = () => getPowerStatus().then(setPower)
    load()
    const id = setInterval(load, POWER_POLL_MS)
    return () => clearInterval(id)
  }, [])

  const goToSleep = useCallback(() => {
    setLanguage('en')
    navigate('/personnel/sleep')
  }, [navigate, setLanguage])

  const idle = useIdleCountdown({
    enabled: !BARE_SCREENS.has(screen),
    idleSeconds: IDLE_SECONDS,
    countdownSeconds: COUNTDOWN_SECONDS,
    onExpire: goToSleep,
  })

  const critical = powerLevel(power) === 'critical'
  const ctx = useMemo(() => ({ t, language, setLanguage, power }), [t, language, setLanguage, power])

  const screenTitle = {
    scan: t.scan.screen,
    results: t.results.screen,
    medicine: t.medicine.screen,
    search: t.search.screen,
  }[screen]

  const powerProps = {
    pluggedIn: power.pluggedIn,
    percent: power.percent,
    pluggedInLabel: t.common.pluggedIn,
    label: power.pluggedIn ? t.common.pluggedIn : t.common.battery(power.percent),
  }

  return (
    <KioskContext.Provider value={ctx}>
      <div className="kiosk" lang={language}>
        {!BARE_SCREENS.has(screen) && (
          <KioskTopBar
            brand={t.brand}
            screenTitle={screenTitle}
            home={screen !== 'home' ? { label: t.common.home, onClick: () => navigate('/personnel/home') } : null}
            language={{
              code: LANGUAGES.find((l) => l.code === language).short,
              label: t.common.language,
              onClick: () => setLanguageOpen(true),
            }}
            power={powerProps}
          />
        )}
        <main className="kiosk__main">
          <Outlet />
        </main>

        <LanguageModal
          open={languageOpen}
          languages={LANGUAGES}
          value={language}
          strings={t.modals.language}
          doneLabel={t.common.done}
          onChange={setLanguage}
          onDone={() => setLanguageOpen(false)}
        />
        <StillThereModal
          open={idle.secondsLeft !== null}
          secondsLeft={idle.secondsLeft ?? COUNTDOWN_SECONDS}
          totalSeconds={COUNTDOWN_SECONDS}
          strings={t.modals.stillThere}
          onFinish={() => {
            idle.stay()
            goToSleep()
          }}
          onStay={idle.stay}
        />
        <BatteryModal
          open={critical && !batteryDismissed && screen !== 'sleep'}
          percent={power.percent}
          minutesLeft={power.minutesLeft}
          strings={t.modals.battery}
          okLabel={t.common.ok}
          onOk={() => setBatteryDismissed(true)}
        />
      </div>
    </KioskContext.Provider>
  )
}
