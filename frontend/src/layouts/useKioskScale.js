import { useLayoutEffect } from 'react'

// The kiosk is designed at this size (CSS px). Any other screen gets the same design, scaled to fit,
// so the LCD size can change without touching the pages. Portrait layouts live in @media (orientation: portrait).
const LONG_SIDE = 1280
const SHORT_SIDE = 800

/**
 * Scales the page to the screen while the kiosk is open; the admin portal is never scaled.
 * Zoom multiplies vh / vw too, so CSS using them must divide by var(--kiosk-scale, 1).
 */
export default function useKioskScale() {
  useLayoutEffect(() => {
    const root = document.documentElement
    const fit = () => {
      const { innerWidth: w, innerHeight: h } = window
      const portrait = h >= w // same rule as CSS (orientation: portrait)
      const scale = Math.min(w / (portrait ? SHORT_SIDE : LONG_SIDE), h / (portrait ? LONG_SIDE : SHORT_SIDE))
      if (!scale) return // window not laid out yet
      root.style.zoom = scale
      root.style.setProperty('--kiosk-scale', scale)
    }
    fit()
    window.addEventListener('resize', fit)
    return () => {
      window.removeEventListener('resize', fit)
      root.style.zoom = ''
      root.style.removeProperty('--kiosk-scale')
    }
  }, [])
}
