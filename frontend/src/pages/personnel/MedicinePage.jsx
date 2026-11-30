import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import DoseChip from '../../components/atoms/DoseChip.jsx'
import Icon from '../../components/atoms/Icon.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import Tabs from '../../components/atoms/Tabs.jsx'
import AudioPlayer from '../../components/molecules/AudioPlayer.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { getMedicine, readAloud } from '../../services/api.js'
import { formatDate } from '../../services/format.js'
import './personnel.css'

const TAB_IDS = ['uses', 'precautions', 'sideEffects', 'storage']

export default function MedicinePage() {
  const { id } = useParams()
  const { state } = useLocation()
  const navigate = useNavigate()
  const { t, language } = useKiosk()
  const [medicine, setMedicine] = useState(null)
  // Which request failed ("id:lang"), so a new id or language clears the error without an extra render.
  const [failedKey, setFailedKey] = useState(null)
  const requestKey = `${id}:${language}`
  const [tab, setTab] = useState('precautions')
  const [audio, setAudio] = useState({ playing: false, elapsed: 0, duration: 0 })
  const timer = useRef(null)

  // Re-fetch when the language changes so the explanation switches too.
  useEffect(() => {
    let current = true
    getMedicine(id, language)
      .then((m) => current && setMedicine(m))
      .catch(() => current && setFailedKey(`${id}:${language}`))
    return () => {
      current = false
    }
  }, [id, language])

  const stop = () => {
    clearInterval(timer.current)
    setAudio({ playing: false, elapsed: 0, duration: 0 })
  }

  useEffect(() => () => clearInterval(timer.current), [])

  // TODO(tts): play the real clip from /api/voice/speak; this only simulates progress.
  const play = async () => {
    const { duration } = await readAloud(id)
    setAudio({ playing: true, elapsed: 0, duration })
    clearInterval(timer.current)
    timer.current = setInterval(() => {
      setAudio((a) => {
        if (a.elapsed + 1 >= a.duration) {
          clearInterval(timer.current)
          return { playing: false, elapsed: 0, duration: 0 }
        }
        return { ...a, elapsed: a.elapsed + 1 }
      })
    }, 1000)
  }

  if (failedKey === requestKey) {
    return (
      <div className="kiosk-page">
        <InlineAlert tone="error" title={t.medicine.loadError} />
        <Button variant="ghost" size="l" icon="back" onClick={() => navigate(-1)}>
          {t.medicine.backGeneric}
        </Button>
      </div>
    )
  }
  if (!medicine) return <div className="kiosk-page" aria-busy="true" />

  const lookAlike = medicine.lookAlikes[0]
  const fromResults = state?.from === 'results'
  const audioLabels = { ...t.medicine.audio, description: null }

  return (
    <div className="kiosk-page medicine">
      <div className="medicine__main">
        <div className="medicine__chips">
          <StatusChip status="verified" size="s" label={t.status.verified} />
          {lookAlike && <StatusChip status="lookalike" size="s" label={t.status.lookalike} />}
        </div>
        <h1 className="t-display-s">{medicine.name}</h1>
        <div className="medicine__dose">
          <DoseChip strength={medicine.strength} form={medicine.form} size="m" />
          <span className="t-p-s t-secondary">{t.medicine.generic(medicine.generic)}</span>
        </div>
        {lookAlike && <InlineAlert tone="warning" size="s" title={t.medicine.confuseWith(`${lookAlike.name} ${lookAlike.strength}`)} />}

        <Tabs
          label={medicine.name}
          tabs={TAB_IDS.map((tid) => ({ id: tid, label: t.medicine.tabs[tid] }))}
          value={tab}
          onChange={setTab}
        />
        <div className="medicine__panel" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
          {/* "How to take" has no tab of its own (not in the mockup), so it leads the Uses tab. */}
          {tab === 'uses' && medicine.info.howToTake.length > 0 && (
            <>
              <h2 className="t-caps medicine__subhead">{t.medicine.howToTake}</h2>
              <ul>
                {medicine.info.howToTake.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
              <h2 className="t-caps medicine__subhead">{t.medicine.tabs.uses}</h2>
            </>
          )}
          <ul>
            {medicine.info[tab].map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
        {audio.playing && (
          <AudioPlayer playing elapsed={audio.elapsed} duration={audio.duration} labels={audioLabels} onPause={stop} onStop={stop} />
        )}
      </div>

      <aside className="medicine__side">
        <div className="medicine__photo">
          <Icon name="image" size={40} />
          <span>{t.medicine.photo}</span>
        </div>
        <p className="t-p-tiny t-caption">
          {t.medicine.barcode(medicine.codes[0] ?? '—')}
          <br />
          {t.medicine.verifiedBy(formatDate(medicine.verifiedOn), medicine.verifiedBy)}
        </p>
        <div className="medicine__side-actions">
          {!audio.playing && <AudioPlayer playing={false} labels={audioLabels} onPlay={play} />}
          <Button variant="ghost" size="l" icon="back" fullWidth onClick={() => (fromResults ? navigate('/personnel/results') : navigate(-1))}>
            {fromResults ? t.medicine.back : t.medicine.backGeneric}
          </Button>
        </div>
      </aside>
    </div>
  )
}
