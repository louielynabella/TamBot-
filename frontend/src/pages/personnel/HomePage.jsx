import { useNavigate } from 'react-router-dom'
import Mascot from '../../components/atoms/Mascot.jsx'
import ActionCard from '../../components/molecules/ActionCard.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import './personnel.css'

export default function HomePage() {
  const navigate = useNavigate()
  // Voice (listening, confirm, commands) lives in PersonnelLayout, shared with the top-bar mic.
  const { t, startVoice } = useKiosk()

  return (
    <div className="kiosk-page">
      <div className="home__intro">
        <Mascot pose="askMe" size={96} />
        <div>
          <h1 className="t-display-s">{t.home.title}</h1>
          <p className="t-p-base t-secondary">{t.home.subtitle}</p>
        </div>
      </div>

      <div className="home__grid">
        <ActionCard
          className="home__scan"
          variant="primary"
          icon="scan"
          title={t.home.scan}
          subtitle={t.home.scanSub}
          onClick={() => navigate('/personnel/scan')}
        />
        <ActionCard icon="search" title={t.home.search} subtitle={t.home.searchSub} onClick={() => navigate('/personnel/search')} />
        <ActionCard icon="mic" title={t.home.voice} subtitle={t.home.voiceSub} onClick={startVoice} />
      </div>
    </div>
  )
}
