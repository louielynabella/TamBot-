// Every backend call goes through this file so pages never build URLs themselves.
// Medicine data is live (backend SQLite). Calls still marked "mock" are replaced in later phases.
import { adminUser } from './mockData.js'

// Development: Vite (5173) and the API (8000) are separate (VITE_API_URL in frontend/.env).
// Production build: the backend serves this app itself, so API calls always go to the same address
// the page came from (''). That way the screens also work when opened from another computer
// (http://<pi-address>:8000/personnel), not only on the Pi as http://localhost:8000.
const API_URL = import.meta.env.DEV ? (import.meta.env.VITE_API_URL ?? 'http://localhost:8000') : ''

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
  return res.status === 204 ? null : res.json() // 204 = success with no body (e.g. delete)
}

// Small delay so loading states are visible during development.
const mock = (value, ms = 150) => new Promise((resolve) => setTimeout(() => resolve(structuredClone(value)), ms))

/** Kiosk status for one medicine record: look-alike beats verified because it needs a check. */
export function kioskStatus(medicine) {
  if (!medicine) return 'notfound'
  if (medicine.status === 'draft') return 'sample' // demo only (KIOSK_SHOW_SAMPLES)
  return medicine.lookAlikeIds.length ? 'lookalike' : 'verified'
}

// ---------- System ----------
export const getHealth = () => request('/api/health')

// ---------- Kiosk ----------

/**
 * Read the barcodes in the camera frame right now. Each slot has its medicine, or null = not registered.
 * Rejects with ApiError status 503 (detail.error = camera_unavailable | barcode_reader_unavailable).
 */
export const scanFrame = async () => {
  const { frame, slots } = await request('/api/scans/current')
  return { frame, slots: slots.map((s) => ({ ...s, status: kioskStatus(s.medicine) })) }
}

/**
 * Read the label held in front of the kiosk camera (OCR). Returns { text, matches: [{ medicine,
 * confidence 0-1, matchedText }] }, best first; matches are suggestions for staff to confirm.
 * Rejects with ApiError 503 (detail.error = ocr_engine_unavailable | camera_unavailable).
 */
export const readLabel = async () => {
  const { text, matches } = await request('/api/ocr/camera', { method: 'POST' })
  return { text, matches: matches.map((r) => ({ ...r, medicine: { ...r.medicine, kioskStatus: kioskStatus(r.medicine) } })) }
}

/** Live camera preview (MJPEG), shown with a plain <img src>. */
export const scanPreviewUrl = `${API_URL}/api/scans/preview`

/** One verified medicine with its explanation in `lang` (falls back to English per field). */
export const getMedicine = (id, lang = 'en') => request(`/api/medicines/${encodeURIComponent(id)}?lang=${lang}`)

/** Medicine for a scanned/typed barcode. Rejects with ApiError status 404 if not registered. */
export const getMedicineByBarcode = (code, lang = 'en') =>
  request(`/api/medicines/barcode/${encodeURIComponent(code)}?lang=${lang}`)

/** Up to 50 medicines whose name contains `query`. Empty query returns nothing (search screen starts blank). */
export const searchMedicines = async (query) => {
  const q = query.trim()
  if (!q) return []
  const rows = await request(`/api/medicines?q=${encodeURIComponent(q)}`)
  return rows.map((m) => ({ ...m, kioskStatus: kioskStatus(m) }))
}

/**
 * Listen on the kiosk microphone (English, offline Vosk) until the nurse stops talking.
 * Resolves { heard, intent: scan | readAgain | goBack | help | medicine | unknown, medicine, soundsLike }.
 * Rejects with ApiError 503 (detail.error = voice_model_missing | microphone_unavailable) or 409 (busy).
 */
export const listenForVoice = () => request('/api/voice/listen', { method: 'POST' })

/**
 * Listen on the kiosk microphone and return what was said, not treated as a command (Ask screen).
 * Resolves { heard } ("" if nobody spoke). Same errors as listenForVoice(); cancel with cancelListening().
 */
export const dictate = () => request('/api/voice/dictate', { method: 'POST' })

/**
 * Ask about one medicine. `ask` = { question } (typed or spoken) or { section } (suggested question).
 * Calls onEvent(event) for each event as it arrives (the AI's answer comes in pieces):
 *   { type: 'answer', kind: 'record' | 'refused' | 'notInRecord', section?, lines?, speakable }
 *   { type: 'start', kind: 'ai', speakable } · { type: 'delta', text } · { type: 'done', sources }
 *   { type: 'error', error: 'ai_unavailable' | 'ai_model_missing' }
 * Resolves when the answer is complete. Rejects with ApiError if the request itself fails.
 */
export async function askAboutMedicine(medicineId, ask, lang, onEvent) {
  const path = `/api/medicines/${encodeURIComponent(medicineId)}/ask`
  const res = await fetch(`${API_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...ask, lang }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(`POST ${path} failed: ${res.status}`, res.status, body.detail)
  }
  // Newline-delimited JSON: one event per line, possibly split across network chunks.
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    const lines = buffer.split('\n')
    buffer = lines.pop()
    lines.filter(Boolean).forEach((line) => onEvent(JSON.parse(line)))
  }
  if (buffer.trim()) onEvent(JSON.parse(buffer))
}

/** `text` as speech (WAV made offline by Piper), as an object URL for an <audio> element. */
export async function speechUrl(text, lang = 'en') {
  const res = await fetch(`${API_URL}/api/voice/speak`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language: lang }),
  })
  if (!res.ok) throw new ApiError(`POST /api/voice/speak failed: ${res.status}`, res.status)
  return URL.createObjectURL(await res.blob())
}

/** Stop a listenForVoice() early; it then resolves with heard = "". */
export const cancelListening = () => request('/api/voice/listen/cancel', { method: 'POST' }).catch(() => {})

/**
 * URL of a medicine's explanation as speech (WAV made offline by Piper), for an <audio> element.
 * Languages without a Piper voice are read in English.
 */
export const readAloudUrl = (medicineId, lang = 'en') => `${API_URL}/api/voice/medicines/${encodeURIComponent(medicineId)}?lang=${lang}`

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

/** One page of records, drafts included: { records, total (all matches), lastEdited (ISO) }. */
export const listMedicineRecords = ({ q = '', page = 1, size = 50 } = {}) =>
  request(`/api/admin/medicines?q=${encodeURIComponent(q)}&page=${page}&size=${size}`)

/** One record for the edit form, with raw text for every language. */
export const getMedicineRecord = (id) => request(`/api/admin/medicines/${encodeURIComponent(id)}`)

const send = (method, path, body) => request(path, { method, body: JSON.stringify(body) })

export const createMedicine = (record) => send('POST', '/api/admin/medicines', record)
export const updateMedicine = (id, record) => send('PUT', `/api/admin/medicines/${encodeURIComponent(id)}`, record)
export const deleteMedicine = (id) => request(`/api/admin/medicines/${encodeURIComponent(id)}`, { method: 'DELETE' })

/** Rejects with fieldErrors(err).code = 'invalid_code' | 'duplicate_code' (err.detail.linkedTo names the owner). */
export const linkCode = (id, code) => send('POST', `/api/admin/medicines/${encodeURIComponent(id)}/codes`, { code })
export const unlinkCode = (id, code) =>
  request(`/api/admin/medicines/${encodeURIComponent(id)}/codes/${encodeURIComponent(code)}`, { method: 'DELETE' })

// FastAPI's own validation errors -> the same short codes our routes use.
const PYDANTIC_CODES = { missing: 'required', string_too_short: 'required', string_too_long: 'too_long' }

/**
 * Turn an ApiError into { fieldName: errorCode }, e.g. { genericName: 'duplicate_record' }.
 * Handles both our {fields: {...}} errors and FastAPI's list of {loc, type} errors.
 */
export function fieldErrors(err) {
  const detail = err?.detail
  if (detail?.fields) return detail.fields
  if (Array.isArray(detail)) {
    // loc looks like ['body', 'texts', 'en', 'uses']; drop 'body' to get 'texts.en.uses'
    return Object.fromEntries(detail.map((e) => [e.loc.slice(1).join('.'), PYDANTIC_CODES[e.type] ?? 'invalid']))
  }
  return {}
}

/**
 * Products in the Philippine FDA reference list matching `query` (generic, brand, strength or
 * registration number): { loaded, results: [{ registrationNumber, generic, brand, strength, form,
 * classification, expired, ... }] }. loaded = false until `python -m app.fda_import` has run.
 */
export const searchFdaProducts = (query) => request(`/api/admin/fda-products?q=${encodeURIComponent(query)}`)

/**
 * "Draft with AI": { texts: { en, fil, ceb }, warnings: { 'texts.fil.uses': errorCode }, model }. Nothing is saved.
 * Rejects with ApiError 503 (detail.error = ai_key_missing | ai_offline | ...; see admin.form.ai.errors).
 */
export const draftMedicineText = (details) => send('POST', '/api/admin/draft', details)

/** Never-translate medicine names and the EN/FIL/CEB medical word list: { names, terms: [{ en, fil, ceb }] }. */
export const getGlossary = () => request('/api/admin/glossary')

/** MOCK until sign-in exists. Returns the signed-in admin. */
export const getCurrentAdmin = () => mock(adminUser, 0)
