// Every backend call goes through this file so pages never build URLs themselves.
// Medicine data is live (backend SQLite). Calls still marked "mock" are replaced in later phases.
import { adminUser, voiceResult } from './mockData.js'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

/** Error with the HTTP status attached, so callers can tell "not found" (404) from "server down". */
export class ApiError extends Error {
  constructor(message, status, detail) {
    super(message)
    this.status = status
    this.detail = detail
  }
}

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(`${options.method ?? 'GET'} ${path} failed: ${res.status}`, res.status, body.detail)
  }
  return res.json()
}

// Small delay so loading states are visible during development.
const mock = (value, ms = 150) => new Promise((resolve) => setTimeout(() => resolve(structuredClone(value)), ms))

/** Kiosk status for one medicine record: look-alike beats verified because it needs a check. */
export function kioskStatus(medicine) {
  if (!medicine) return 'notfound'
  return medicine.lookAlikeIds.length ? 'lookalike' : 'verified'
}

// ---------- System ----------
export const getHealth = () => request('/api/health')

// ---------- Kiosk ----------

/** Codes in the current camera frame, each with its medicine (or null = not registered). */
export const getScanSession = async () => {
  const { slots } = await request('/api/scans/current')
  return slots.map((s) => ({ ...s, status: kioskStatus(s.medicine) }))
}

/** One verified medicine with its explanation in `lang` (falls back to English per field). */
export const getMedicine = (id, lang = 'en') => request(`/api/medicines/${encodeURIComponent(id)}?lang=${lang}`)

/** Medicine for a scanned/typed barcode. Rejects with ApiError status 404 if not registered. */
export const getMedicineByBarcode = (code, lang = 'en') =>
  request(`/api/medicines/barcode/${encodeURIComponent(code)}?lang=${lang}`)

/** Verified medicines whose name contains `query`. Empty query returns nothing (search screen starts blank). */
export const searchMedicines = async (query) => {
  const q = query.trim()
  if (!q) return []
  const rows = await request(`/api/medicines?q=${encodeURIComponent(q)}`)
  return rows.map((m) => ({ ...m, kioskStatus: kioskStatus(m) }))
}

/**
 * MOCK until the voice-input phase (POST /api/voice/listen, Vosk).
 * The transcript is fake, but the medicines it resolves to come from the real database.
 */
export const listenForMedicine = async () => {
  await mock(null, 2500) // stands in for the time spent listening
  const [match] = await searchMedicines(voiceResult.searchFor)
  if (!match) return { heard: voiceResult.heard, medicine: null, soundsLike: null }
  const medicine = await getMedicine(match.id)
  const soundsLike = medicine.lookAlikes.find((l) => l.kind !== 'look') ?? null
  return { heard: voiceResult.heard, medicine, soundsLike }
}

/** MOCK until the voice-output phase (POST /api/voice/speak, Piper). Returns clip length in seconds. */
export const readAloud = (medicineId) => mock({ medicineId, duration: 40 })

/**
 * MOCK until the Pi deployment phase (GET /api/health/power, UPS HAT).
 * Dev aid: add ?battery=6 (or ?plugged=1) to the URL to try the low/critical states.
 */
export const getPowerStatus = () => {
  const params = new URLSearchParams(window.location.search)
  const percent = Number(params.get('battery') ?? 72)
  return mock({ pluggedIn: params.has('plugged'), percent, minutesLeft: Math.max(1, Math.round(percent * 0.8)) }, 0)
}

// ---------- Admin ----------

/** All records, drafts included: { records, total, lastEdited (ISO) }. */
export const listMedicineRecords = () => request('/api/admin/medicines')

/** MOCK until the admin phase (DELETE /api/admin/medicines/{id}). Does nothing yet. */
export const deleteMedicine = () => mock({ ok: true })

/** MOCK until the admin phase (POST /api/admin/medicines/{id}/codes). Does nothing yet. */
export const linkCode = () => mock({ ok: true })

/** MOCK until sign-in exists. Returns the signed-in admin. */
export const getCurrentAdmin = () => mock(adminUser, 0)
