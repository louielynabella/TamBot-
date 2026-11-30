import { useEffect, useRef, useState } from 'react'

/**
 * Kiosk idle handling. After `idleSeconds` without a touch, start a visible countdown;
 * when it reaches 0 call onExpire (go to sleep, clearing what the last nurse looked at).
 * Returns { secondsLeft | null, stay }.
 */
export default function useIdleCountdown({ enabled, idleSeconds, countdownSeconds, onExpire }) {
  const [secondsLeft, setSecondsLeft] = useState(null)
  const lastActivity = useRef(0)
  const counting = useRef(false)
  const expireRef = useRef(onExpire)

  useEffect(() => {
    expireRef.current = onExpire
  }, [onExpire])

  // Any touch or key counts as activity, unless the countdown is already showing:
  // then only the modal's buttons decide, so a stray tap can't hide the warning.
  useEffect(() => {
    if (!enabled) return undefined
    lastActivity.current = Date.now()
    const mark = () => {
      if (!counting.current) lastActivity.current = Date.now()
    }
    window.addEventListener('pointerdown', mark)
    window.addEventListener('keydown', mark)
    return () => {
      window.removeEventListener('pointerdown', mark)
      window.removeEventListener('keydown', mark)
    }
  }, [enabled])

  useEffect(() => {
    if (!enabled) return undefined
    const tick = setInterval(() => {
      const idleFor = (Date.now() - lastActivity.current) / 1000
      if (idleFor < idleSeconds) return
      const left = Math.max(0, Math.ceil(idleSeconds + countdownSeconds - idleFor))
      counting.current = left > 0
      setSecondsLeft(left > 0 ? left : null)
      if (left === 0) {
        lastActivity.current = Date.now()
        expireRef.current()
      }
    }, 250)
    return () => clearInterval(tick)
  }, [enabled, idleSeconds, countdownSeconds])

  const stay = () => {
    lastActivity.current = Date.now()
    counting.current = false
    setSecondsLeft(null)
  }

  return { secondsLeft: enabled ? secondsLeft : null, stay }
}
