import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import DoseChip from '../../components/atoms/DoseChip.jsx'
import Icon from '../../components/atoms/Icon.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import Tabs from '../../components/atoms/Tabs.jsx'
import AudioPlayer from '../../components/molecules/AudioPlayer.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { getMedicine, readAloudUrl } from '../../services/api.js'
import { formatDate } from '../../services/format.js'
import './personnel.css'

const TAB_IDS = ['uses', 'precautions', 'sideEffects', 'storage']

export default function MedicinePage() {
  const { id } = useParams()
  const { state } = useLocation()
  const navigate = useNavigate()
  const { t, language, setVoiceHandlers } = useKiosk()
  const [medicine, setMedicine] = useState(null)
  // Which request failed ("id:lang"), so a new id or language clears the error without an extra render.
  const [failedKey, setFailedKey] = useState(null)
  const requestKey = `${id}:${language}`
  const [tab, setTab] = useState('precautions')
  // Read aloud. status: idle | loading | playing | paused | error. `key` ties it to one medicine +
  // language, so switching either shows the idle state without an extra effect.
  const [audio, setAudio] = useState({ key: null, status: 'idle', elapsed: 0, duration: 0 })
  const player = useRef(null) // the <audio> element (created on first play)
  // Coming Back from Ask: this page was already read aloud, so don't start again.
  const alreadyRead = useRef(Boolean(state?.alreadyRead))

  const update = (changes) => setAudio((a) => ({ ...a, ...changes }))

  const play = useCallback(() => {
    const update = (changes) => setAudio((a) => ({ ...a, ...changes }))
    let el = player.current
    if (!el) {
      // The backend makes the WAV with Piper (a few seconds the first time, then cached).
      el = new Audio(readAloudUrl(id, language))
      el.addEventListener('loadedmetadata', () => update({ duration: el.duration }))
      el.addEventListener('timeupdate', () => update({ elapsed: el.currentTime }))
      el.addEventListener('playing', () => update({ status: 'playing' }))
      el.addEventListener('ended', () => {
        el.currentTime = 0
        update({ status: 'idle', elapsed: 0 })
      })
      el.addEventListener('error', () => {
        player.current = null // the next tap starts a fresh request
        update({ status: 'error' })
      })
      player.current = el
      setAudio({ key: `${id}:${language}`, status: 'loading', elapsed: 0, duration: 0 })
    } else {
      update({ status: 'playing' }) // resume after pause
    }
    el.play().catch(() => {}) // a failed load is reported by the 'error' event above
  }, [id, language])

  // Re-fetch when the language changes so the explanation switches too. Once it has loaded, read
  // it aloud straight away. The kiosk's Chromium allows this without a tap (deploy/kiosk.sh); in a
  // normal browser the tap that opened the page counts.
  useEffect(() => {
    let current = true
    getMedicine(id, language)
      .then((m) => {
        if (!current) return
        setMedicine(m)
        if (!alreadyRead.current && m.status !== 'draft') play() // samples are never read aloud
      })
      .catch(() => current && setFailedKey(`${id}:${language}`))
    return () => {
      current = false
    }
  }, [id, language, play])

  // Silence the clip when the medicine or language changes, and when leaving the page.
  useEffect(
    () => () => {
      player.current?.pause()
      player.current = null
    },
    [id, language],
  )

  const pause = () => {
    player.current?.pause()
    update({ status: 'paused' })
  }

  const stop = () => {
    if (player.current) {
      player.current.pause()
      player.current.currentTime = 0
    }
    update({ status: 'idle', elapsed: 0 })
  }

  // Voice commands: "read again" restarts Read aloud from the top, and the clip pauses while
  // the microphone listens (otherwise it would hear the speaker). Re-registered every render
  // so the handlers always see the current medicine; removed when the page closes.
  useEffect(() => {
    setVoiceHandlers({
      readAgain: () => {
        if (medicine?.status === 'draft') return
        if (player.current) player.current.currentTime = 0
        play()
      },
      beforeListen: () => {
        if (player.current && !player.current.paused) pause()
      },
    })
    return () => setVoiceHandlers(null)
  })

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
  // An FDA sample (demo only): not verified, so no read aloud and no Ask.
  const sample = medicine.status === 'draft'
  const fromResults = state?.from === 'results'
  const sound = audio.key === requestKey ? audio : { status: 'idle', elapsed: 0, duration: 0 }
  const busy = sound.status === 'loading' || sound.status === 'playing' // show the progress bar
  const audioLabels = {
    ...t.medicine.audio,
    description: null,
    read: sound.status === 'paused' ? t.medicine.audio.resume : t.medicine.audio.read,
    playing: sound.status === 'loading' ? t.medicine.audio.preparing : t.medicine.audio.playing,
  }

  return (
    <div className="kiosk-page medicine">
      <div className="medicine__main">
        <div className="medicine__chips">
          <StatusChip status={sample ? 'info' : 'verified'} size="s" label={sample ? t.status.sample : t.status.verified} />
          {lookAlike && <StatusChip status="lookalike" size="s" label={t.status.lookalike} />}
        </div>
        <h1 className="t-display-s">{medicine.name}</h1>
        <div className="medicine__dose">
          <DoseChip strength={medicine.strength} form={medicine.form} size="m" />
          <span className="t-p-s t-secondary">{t.medicine.generic(medicine.generic)}</span>
        </div>
        {sample && <InlineAlert tone="warning" size="s" title={t.medicine.sampleWarning} />}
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
          {sample && medicine.info[tab].length === 0 && <p>{t.medicine.noText}</p>}
          <ul>
            {medicine.info[tab].map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
        {busy && <AudioPlayer playing elapsed={sound.elapsed} duration={sound.duration} labels={audioLabels} onPause={pause} onStop={stop} />}
        {sound.status === 'error' && <InlineAlert tone="warning" size="s" title={t.medicine.audio.error} />}
      </div>

      <aside className="medicine__side">
        <div className="medicine__photo">
          <Icon name="image" size={40} />
          <span>{t.medicine.photo}</span>
        </div>
        <p className="t-p-tiny t-caption">
          {t.medicine.barcode(medicine.codes[0] ?? '—')}
          <br />
          {!sample && t.medicine.verifiedBy(formatDate(medicine.verifiedOn), medicine.verifiedBy)}
        </p>
        <div className="medicine__side-actions">
          {!busy && !sample && <AudioPlayer playing={false} labels={audioLabels} onPlay={play} />}
          {!sample && <Button
            variant="secondary"
            size="l"
            icon="mic"
            fullWidth
            onClick={() => {
              // Mark this page as already read, so coming Back from Ask doesn't read it aloud again.
              navigate('.', { replace: true, state: { ...state, alreadyRead: true } })
              navigate(`/personnel/medicine/${id}/ask`)
            }}
          >
            {t.ask.open}
          </Button>}
          <Button variant="ghost" size="l" icon="back" fullWidth onClick={() => (fromResults ? navigate('/personnel/results') : navigate(-1))}>
            {fromResults ? t.medicine.back : t.medicine.backGeneric}
          </Button>
        </div>
      </aside>
    </div>
  )
}
