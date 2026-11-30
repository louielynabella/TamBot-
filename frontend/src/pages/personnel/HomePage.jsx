import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Mascot from '../../components/atoms/Mascot.jsx'
import ActionCard from '../../components/molecules/ActionCard.jsx'
import VoiceConfirmModal from '../../components/organisms/modals/VoiceConfirmModal.jsx'
import VoiceListeningModal from '../../components/organisms/modals/VoiceListeningModal.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { listenForMedicine } from '../../services/api.js'
import './personnel.css'

export default function HomePage() {
  const navigate = useNavigate()
  const { t } = useKiosk()
  const [voice, setVoice] = useState({ step: 'idle' }) // idle | listening | confirm
  const attempt = useRef(0)

  const listen = async () => {
    // Each attempt gets a number so a cancelled one can't open the confirm step late.
    const id = ++attempt.current
    setVoice({ step: 'listening' })
    const result = await listenForMedicine()
    if (attempt.current === id) setVoice({ step: 'confirm', ...result })
  }

  const cancel = () => {
    attempt.current++
    setVoice({ step: 'idle' })
  }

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
        <ActionCard icon="mic" title={t.home.voice} subtitle={t.home.voiceSub} onClick={listen} />
      </div>

      <VoiceListeningModal open={voice.step === 'listening'} strings={t.modals.listening} cancelLabel={t.common.cancel} onCancel={cancel} />
      <VoiceConfirmModal
        open={voice.step === 'confirm'}
        heard={voice.heard}
        medicine={voice.medicine}
        soundsLike={voice.soundsLike}
        strings={t.modals.voiceConfirm}
        onRetry={listen}
        onConfirm={() => navigate(`/personnel/medicine/${voice.medicine.id}`, { state: { from: 'voice' } })}
      />
    </div>
  )
}
