import { useSyncExternalStore } from 'react'

// Light / dark mode. The choice sits on <html data-theme> (tokens.css re-maps the colours)
// and is remembered on this device. With no saved choice, light, the kiosk default.
const KEY = 'tambot-theme'
const listeners = new Set()

function read() {
  try {
    return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light'
  } catch {
    return 'light'
  }
}

let current = read()

/** Called once from main.jsx, before React renders, so the page never flashes the wrong theme. */
export function applyTheme(theme = current) {
  current = theme
  document.documentElement.dataset.theme = theme
}

export function setTheme(theme) {
  applyTheme(theme)
  try {
    localStorage.setItem(KEY, theme)
  } catch {
    // Storage unavailable (private mode): the choice lasts until reload.
  }
  listeners.forEach((fn) => fn())
}

export function toggleTheme() {
  setTheme(current === 'dark' ? 'light' : 'dark')
}

function subscribe(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

/** Current theme ('light' | 'dark'); re-renders when it changes anywhere in the app. */
export function useTheme() {
  return useSyncExternalStore(subscribe, () => current)
}
