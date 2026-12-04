import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import DoseChip from '../../components/atoms/DoseChip.jsx'
import Icon from '../../components/atoms/Icon.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import AudioPlayer from '../../components/molecules/AudioPlayer.jsx'
import OnScreenKeyboard from '../../components/organisms/OnScreenKeyboard.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { LANGUAGES } from '../../i18n/index.js'
import { askAboutMedicine, cancelListening, dictate, getMedicine, speechUrl } from '../../services/api.js'
import { formatDate } from '../../services/format.js'
import './personnel.css'

const SECTIONS = ['uses', 'howToTake', 'precautions', 'sideEffects', 'storage']
const KIND_ICON = { record: 'check', ai: 'cpu', refused: 'warning', notInRecord: 'info', lines: 'check', greeting: 'pill', unclear: 'info', error: 'error' }
// Fixed screen messages (not from the record): read aloud in the screen's own language.
const FIXED = ['refused', 'notInRecord', 'greeting', 'unclear']

/**
 * "Ask about this medicine": suggested questions, typed questions (on-screen keyboard) and spoken
 * ones (mic). Answers come only from the verified record (see backend/app/services/ask.py) and are
 * read aloud. Nothing asked is saved: the conversation is gone when the page closes.
 */
export default function AskPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { t, language, setVoiceHandlers } = useKiosk()
  const [medicine, setMedicine] = useState(null)
  const [failed, setFailed] = useState(false)
  const [messages, setMessages] = useState([]) // { id, from: 'nurse' | 'tambot', ... }
  const [question, setQuestion] = useState('')
  const [keyboard, setKeyboard] = useState(false)
  const [listening, setListening] = useState(false)
  const [busy, setBusy] = useState(false) // an answer is on its way
  // Read aloud for one answer at a time. status: loading | playing | paused
  const [sound, setSound] = useState(null) // { msgId, status, elapsed, duration }
  const player = useRef(null)
  const nextId = useRef(0)
  const threadEnd = useRef(null)
  const listenAttempt = useRef(0)

  useEffect(() => {
    let current = true
    getMedicine(id, language)
      .then((m) => current && setMedicine(m))
      .catch(() => current && setFailed(true))
    return () => {
      current = false
    }
  }, [id, language])

  // Newest message in view. Runs as answers stream in too.
  useEffect(() => {
    // Braces matter: newer browsers return a Promise from scrollIntoView, and an effect may only return a cleanup function.
    threadEnd.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [messages])

  const stopAudio = () => {
    if (player.current) {
      player.current.pause()
      URL.revokeObjectURL(player.current.src)
      player.current = null
    }
    setSound(null)
  }
  // Silence and free the clip when leaving the page.
  useEffect(() => () => player.current?.pause(), [])

  const updateMessage = (msgId, changes) =>
    setMessages((list) => list.map((m) => (m.id === msgId ? { ...m, ...changes(m) } : m)))

  /** What Read aloud says for an answer. */
  const spokenText = (m) => {
    if (m.kind === 'record') return m.lines.map((l) => l.replace(/\.?$/, '.')).join(' ')
    if (m.kind === 'ai') return m.text
    if (m.kind === 'lines') return m.sources.map((s) => s.line.replace(/.?$/, '.')).join(' ')
    if (m.kind === 'refused') return t.ask.refused
    if (m.kind === 'notInRecord') return t.ask.notInRecord
    if (m.kind === 'greeting') return t.ask.greeting(medicine.name)
    if (m.kind === 'unclear') return t.ask.unclear(medicine.name)
    return null
  }

  /** Which language an answer is read in, or null if it can't be read aloud. */
  const speechLang = (m) => {
    // Fixed messages are the screen's own text, so they are read in the language that text is in.
    if (FIXED.includes(m.kind)) return t.code
    return m.speechLang ?? null // from the backend: English for untranslated record text
  }

  const play = async (m) => {
    const text = spokenText(m)
    const lang = speechLang(m)
    if (!text || !lang) return
    stopAudio()
    setSound({ msgId: m.id, status: 'loading', elapsed: 0, duration: 0 })
    try {
      const el = new Audio(await speechUrl(text, lang))
      player.current = el
      const update = (changes) => setSound((s) => (s && s.msgId === m.id ? { ...s, ...changes } : s))
      el.addEventListener('loadedmetadata', () => update({ duration: el.duration }))
      el.addEventListener('timeupdate', () => update({ elapsed: el.currentTime }))
      el.addEventListener('playing', () => update({ status: 'playing' }))
      el.addEventListener('ended', stopAudio)
      await el.play()
    } catch {
      setSound(null) // no voice or no speaker: the answer is still on screen
    }
  }

  const pauseAudio = () => {
    player.current?.pause()
    setSound((s) => s && { ...s, status: 'paused' })
  }

  const resumeAudio = () => {
    player.current?.play()
    setSound((s) => s && { ...s, status: 'playing' })
  }

  /** Ask one question: { question } or { section }. `shown` is what the nurse's bubble says. */
  const send = async (ask, shown) => {
    if (busy || !shown.trim()) return
    stopAudio()
    setKeyboard(false)
    setQuestion('')
    const askId = nextId.current++
    const answerId = nextId.current++
    setMessages((list) => [...list, { id: askId, from: 'nurse', text: shown }, { id: answerId, from: 'tambot', kind: 'pending' }])
    setBusy(true)
    let final = null
    const onEvent = (e) => {
      if (e.type === 'answer') final = { kind: e.kind, section: e.section, lines: e.lines, sources: e.sources, answerLang: e.answerLang, speechLang: e.speechLang }
      else if (e.type === 'start') final = { kind: 'ai', text: '', answerLang: e.answerLang, speechLang: e.speechLang, streaming: true }
      else if (e.type === 'delta') final = { ...final, text: final.text + e.text }
      else if (e.type === 'done') final = { ...final, sources: e.sources, streaming: false }
      else if (e.type === 'error') final = { kind: 'error', error: e.error }
      const snapshot = final
      updateMessage(answerId, () => snapshot)
    }
    try {
      await askAboutMedicine(id, ask, language, onEvent)
    } catch {
      final = { kind: 'error', error: 'failed' }
      updateMessage(answerId, () => final)
    }
    setBusy(false)
    if (final && final.kind !== 'error') play({ id: answerId, ...final, text: final.text?.trim() })
  }

  const askTyped = () => send({ question }, question)

  const listen = async () => {
    if (listening) {
      listenAttempt.current++
      cancelListening()
      setListening(false)
      return
    }
    const attempt = ++listenAttempt.current
    stopAudio() // the mic must not hear the speaker
    setKeyboard(false)
    setListening(true)
    try {
      const { heard } = await dictate()
      if (attempt !== listenAttempt.current) return
      setListening(false)
      if (heard) send({ question: heard }, heard)
    } catch (err) {
      if (attempt !== listenAttempt.current) return
      setListening(false)
      const answerId = nextId.current++
      setMessages((list) => [...list, { id: answerId, from: 'tambot', kind: 'error', message: t.voice.errors[err.detail?.error] ?? t.voice.errors.failed }])
    }
  }

  // Top-bar voice: pause the answer while the mic listens; "read again" replays the last answer.
  useEffect(() => {
    setVoiceHandlers({
      beforeListen: () => player.current && !player.current.paused && pauseAudio(),
      readAgain: () => {
        const last = [...messages].reverse().find((m) => m.from === 'tambot' && m.kind !== 'pending')
        if (last) play(last)
      },
    })
    return () => setVoiceHandlers(null)
  })

  if (failed) {
    return (
      <div className="kiosk-page">
        <p className="t-p-base">{t.medicine.loadError}</p>
        <Button variant="ghost" size="l" icon="back" onClick={() => navigate(-1)}>
          {t.medicine.backGeneric}
        </Button>
      </div>
    )
  }
  if (!medicine) return <div className="kiosk-page" aria-busy="true" />

  const sectionTitle = (s) => t.medicine.tabs[s] ?? t.medicine.howToTake

  return (
    <div className="ask">
      <div className="ask__body">
        <aside className="ask__side">
          <div className="ask__medicine">
            <span className="t-caps t-secondary">{t.ask.askingAbout}</span>
            <div className="ask__medicine-name">
              <strong className="ask__name">{medicine.name}</strong>
              <DoseChip strength={medicine.strength} form={medicine.form} size="m" />
            </div>
            <StatusChip status="verified" size="s" label={t.ask.verified} />
          </div>

          <h2 className="t-caps t-secondary">{t.ask.suggested}</h2>
          <div className="ask__suggested">
            {SECTIONS.map((s) => (
              <button key={s} type="button" className="ask__suggestion" disabled={busy} onClick={() => send({ section: s }, t.ask.questions[s])}>
                {t.ask.questions[s]}
              </button>
            ))}
          </div>

          <p className="ask__rules t-p-tiny t-caption">
            <Icon name="shield" size={16} />
            {t.ask.rules}
          </p>
          <Button variant="ghost" size="m" icon="back" onClick={() => navigate(-1)}>
            {t.ask.back}
          </Button>
        </aside>

        <section className="ask__chat">
          <div className="ask__thread" aria-live="polite">
            {messages.map((m) =>
              m.from === 'nurse' ? (
                <p key={m.id} className="ask__bubble ask__bubble--nurse">
                  {m.text}
                </p>
              ) : (
                <Answer
                  key={m.id}
                  m={m}
                  t={t}
                  medicine={medicine}
                  sectionTitle={sectionTitle}
                  language={language}
                  sound={sound?.msgId === m.id ? sound : null}
                  canSpeak={m.kind !== 'error' && !m.streaming && Boolean(speechLang(m))}
                  onPlay={() => (sound?.msgId === m.id && sound.status === 'paused' ? resumeAudio() : play(m))}
                  onPause={pauseAudio}
                  onStop={stopAudio}
                />
              ),
            )}
            <div ref={threadEnd} />
          </div>

          <form
            className="ask__composer"
            onSubmit={(e) => {
              e.preventDefault()
              askTyped()
            }}
          >
            <input
              className="ask__input"
              value={listening ? '' : question}
              placeholder={listening ? t.ask.listening : t.ask.placeholder(medicine.name)}
              aria-label={t.ask.placeholder(medicine.name)}
              // inputMode none: use the on-screen keyboard, not the OS one, on the Pi touchscreen
              inputMode="none"
              maxLength={300}
              disabled={listening}
              onFocus={() => setKeyboard(true)}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <Button
              variant={listening ? 'primary' : 'text'}
              size="m"
              icon={listening ? 'stop' : 'mic'}
              iconOnly
              label={listening ? t.ask.stopMic : t.ask.mic}
              onClick={listen}
              disabled={busy}
            />
            <Button variant="primary" size="m" icon="next" iconOnly label={t.ask.send} type="submit" disabled={busy || listening || !question.trim()} />
          </form>
        </section>
      </div>

      {keyboard && (
        <OnScreenKeyboard
          labels={{ group: t.common.keyboard, ...t.search.keys }}
          onKey={(ch) => setQuestion((q) => (q + ch.toLowerCase()).slice(0, 300))}
          onSpace={() => setQuestion((q) => q + ' ')}
          onDelete={() => setQuestion((q) => q.slice(0, -1))}
          onClear={() => setQuestion('')}
        />
      )}
    </div>
  )
}

/** One TamBot answer: label, text, where it came from, and Read aloud. */
function Answer({ m, t, medicine, sectionTitle, language, sound, canSpeak, onPlay, onPause, onStop }) {
  if (m.kind === 'pending') {
    return (
      <div className="ask__answer ask__answer--pending" aria-busy="true">
        <span className="ask__dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </span>
        {t.ask.thinking}
      </div>
    )
  }

  const tone = m.kind === 'refused' ? 'warning' : m.kind === 'error' ? 'error' : 'info'
  const playing = sound && (sound.status === 'playing' || sound.status === 'loading')
  // The answer is in English when Pharmacy hasn't entered this record in the chosen language yet.
  const untranslated = m.answerLang && m.answerLang !== language && LANGUAGES.find((l) => l.code === language)
  return (
    <div className={`ask__answer ask__answer--${tone}`}>
      <p className="ask__kind t-caps">
        <Icon name={KIND_ICON[m.kind]} size={18} />
        {t.ask.kinds[m.kind]}
      </p>

      {m.kind === 'record' &&
        (m.lines.length === 1 ? (
          <p className="ask__text">{m.lines[0]}</p>
        ) : (
          <ul className="ask__text">
            {m.lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        ))}
      {m.kind === 'ai' && <p className="ask__text">{m.text}</p>}
      {m.kind === 'lines' && (
        <>
          <p className="ask__source t-p-tiny t-caption">{t.ask.linesIntro}</p>
          <ul className="ask__text">
            {m.sources.map((s) => (
              <li key={s.line}>
                {s.line} <span className="t-p-tiny t-caption">({sectionTitle(s.section)})</span>
              </li>
            ))}
          </ul>
        </>
      )}
      {m.kind === 'refused' && <p className="ask__text">{t.ask.refused}</p>}
      {m.kind === 'notInRecord' && <p className="ask__text">{t.ask.notInRecord}</p>}
      {m.kind === 'greeting' && <p className="ask__text">{t.ask.greeting(medicine.name)}</p>}
      {m.kind === 'unclear' && <p className="ask__text">{t.ask.unclear(medicine.name)}</p>}
      {m.kind === 'error' && <p className="ask__text">{m.message ?? t.ask.errors[m.error] ?? t.ask.errors.failed}</p>}
      {untranslated && !m.streaming && <p className="ask__source t-p-tiny t-caption">{t.ask.notTranslated(untranslated.name)}</p>}

      {canSpeak &&
        (playing ? (
          <AudioPlayer
            playing
            elapsed={sound.elapsed}
            duration={sound.duration}
            labels={{ ...t.medicine.audio, playing: sound.status === 'loading' ? t.medicine.audio.preparing : t.medicine.audio.playing }}
            onPause={onPause}
            onStop={onStop}
          />
        ) : (
          <Button variant="ghost" size="m" icon="volume" onClick={onPlay}>
            {sound?.status === 'paused' ? t.medicine.audio.resume : t.ask.readAgain}
          </Button>
        ))}

      {m.kind === 'record' && <p className="ask__source t-p-tiny t-caption">{t.ask.recordSource(sectionTitle(m.section), formatDate(medicine.verifiedOn))}</p>}
      {m.kind === 'ai' && !m.streaming && (
        <div className="ask__source t-p-tiny t-caption">
          {m.sources?.length ? (
            <>
              {t.ask.aiSource}
              <ul>
                {m.sources.map((s) => (
                  <li key={s.line}>
                    <strong>{sectionTitle(s.section)}:</strong> {s.line}
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <span className="ask__no-source">{t.ask.aiNoSource}</span>
          )}
        </div>
      )}
    </div>
  )
}
