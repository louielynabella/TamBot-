import { useNavigate } from 'react-router-dom'
import Mascot from '../../components/atoms/Mascot.jsx'
import ThemeToggle from '../../components/atoms/ThemeToggle.jsx'
import ActionCard from '../../components/molecules/ActionCard.jsx'
import { LANGUAGES } from '../../i18n/index.js'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import './personnel.css'

export default function WelcomePage() {
  const navigate = useNavigate()
  const { t, setLanguage } = useKiosk()

  const choose = (code) => {
    setLanguage(code)
    navigate('/personnel/home')
  }

  return (
    <div className="welcome">
      <ThemeToggle labels={{ light: t.common.lightMode, dark: t.common.darkMode }} className="welcome__theme" />
      <Mascot pose="hello" size={180} />
      <h1 className="t-display-s">{t.welcome.title}</h1>
      <p className="t-p-l t-secondary">{t.welcome.subtitle}</p>
      <div className="welcome__choices">
        {LANGUAGES.map((lang, i) => (
          <ActionCard
            key={lang.code}
            size="s"
            variant={i === 0 ? 'primary' : 'secondary'}
            title={lang.name}
            subtitle={lang.start}
            onClick={() => choose(lang.code)}
          />
        ))}
      </div>
      <p className="t-p-xs t-caption">{t.welcome.note}</p>
    </div>
  )
}
