import { useCallback, useRef, useState } from 'react'
import { cancelListening, listenForVoice } from '../services/api.js'

const BUSY_RETRY_MS = 700 // after Cancel, the backend needs a moment to release the microphone

/**
 * Voice commands for the whole kiosk (top-bar mic and the Home card share this).
 * voice.step: idle | listening | confirm (a medicine to confirm) | message (problem) | help
 *
 * A page can register handlers with setHandlers({ ... }) and remove them with setHandlers(null):
 *   readAgain()    - the medicine page restarts Read aloud
 *   beforeListen() - e.g. pause Read aloud, so the mic doesn't hear the speaker
 */
export default function useVoiceCommands({ navigate, t }) {
  const [voice, setVoice] = useState({ step: 'idle' })
  const attempt = useRef(0) // a cancelled listen must not open a modal when it finishes later
  const handlers = useRef({})
  const setHandlers = useCallback((h) => {
    handlers.current = h ?? {}
  }, [])

  const close = () => setVoice({ step: 'idle' })
  const message = (title, text, heard) => setVoice({ step: 'message', title, message: text, heard })

  const act = (result) => {
    const v = t.voice
    switch (result.intent) {
      case 'medicine':
        return setVoice({ step: 'confirm', ...result })
      case 'scan':
        close()
        return navigate('/personnel/scan')
      case 'goBack':
        close()
        return navigate(-1)
      case 'help':
        return setVoice({ step: 'help' })
      case 'readAgain':
        if (!handlers.current.readAgain) return message(v.readAgainTitle, v.readAgainHint)
        close()
        return handlers.current.readAgain()
      default:
        return result.heard ? message(v.notUnderstood, v.notUnderstoodHint(result.heard)) : message(v.notHeard, v.notHeardHint)
    }
  }

  const start = async () => {
    const id = ++attempt.current
    handlers.current.beforeListen?.()
    setVoice({ step: 'listening' })
    const listen = () => listenForVoice()
    try {
      let result
      try {
        result = await listen()
      } catch (err) {
        if (err.status !== 409) throw err
        await new Promise((r) => setTimeout(r, BUSY_RETRY_MS)) // previous listen still stopping
        result = await listen()
      }
      if (attempt.current === id) act(result)
    } catch (err) {
      if (attempt.current === id) message(t.voice.failed, t.voice.errors[err.detail?.error] ?? t.voice.errors.failed)
    }
  }

  const cancel = () => {
    attempt.current++
    cancelListening()
    close()
  }

  return { voice, start, cancel, close, setHandlers }
}
