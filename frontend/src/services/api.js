// Every backend call goes through this file so pages never build URLs themselves.
// Feature calls return mock data for now; each says which backend route will replace it.
import { adminUser, medicines, scanSession, voiceResult } from './mockData.js'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) throw new Error(`${options.method ?? 'GET'} ${path} failed: ${res.status}`)
  return res.json()
}

// Small delay so loading states are visible during development.
const mock = (value, ms = 150) => new Promise((resolve) => setTimeout(() => resolve(structuredClone(value)), ms))

const byId = (id) => medicines.find((m) => m.id === id)

/** Kiosk status for one medicine record: look-alike beats verified because it needs a check. */
export function kioskStatus(medicine) {
  if (!medicine) return 'notfound'
  return medicine.lookAlikeIds.length ? 'lookalike' : 'verified'
}

// ---------- Live ----------
export const getHealth = () => request('/api/health')

// ---------- Kiosk (mock) ----------

/** TODO(backend): GET /api/scans/current, fed by services/scanner.py. */
export const getScanSession = () =>
  mock(
    scanSession.map((s) => {
      const medicine = byId(s.medicineId) ?? null
      return { ...s, medicine, status: kioskStatus(medicine) }
    }),
  )

/** TODO(backend): GET /api/medicines/{id} */
export const getMedicine = (id) => {
  const medicine = byId(id)
  if (!medicine) return Promise.reject(new Error(`No medicine ${id}`))
  return mock({ ...medicine, lookAlikes: medicine.lookAlikeIds.map(byId), status: kioskStatus(medicine) })
}

/** TODO(backend): GET /api/medicines?q= (kiosk shows verified records only). */
export const searchMedicines = (query) => {
  const q = query.trim().toLowerCase()
  if (!q) return mock([], 0)
  return mock(
    medicines
      .filter((m) => m.status === 'verified' && m.name.toLowerCase().includes(q))
      .map((m) => ({ ...m, kioskStatus: kioskStatus(m) })),
    0,
  )
}

/** TODO(backend): POST /api/voice/listen, fed by services/stt.py (Vosk). */
export const listenForMedicine = () =>
  mock({ heard: voiceResult.heard, medicine: byId(voiceResult.medicineId), soundsLike: byId(voiceResult.soundsLikeId) }, 2500)

/** TODO(backend): POST /api/voice/speak, fed by services/tts.py (Piper). Returns clip length in seconds. */
export const readAloud = (medicineId) => mock({ medicineId, duration: 40 })

/**
 * TODO(backend): GET /api/health/power (Pi UPS HAT).
 * Dev aid: add ?battery=6 (or ?plugged=1) to the URL to try the low/critical states.
 */
export const getPowerStatus = () => {
  const params = new URLSearchParams(window.location.search)
  const percent = Number(params.get('battery') ?? 72)
  return mock({ pluggedIn: params.has('plugged'), percent, minutesLeft: Math.max(1, Math.round(percent * 0.8)) }, 0)
}

// ---------- Admin (mock) ----------

/** TODO(backend): GET /api/admin/medicines */
export const listMedicineRecords = () => mock({ records: medicines, total: medicines.length, lastEdited: '2 h ago' })

/** TODO(backend): DELETE /api/admin/medicines/{id} */
export const deleteMedicine = (id) => {
  const i = medicines.findIndex((m) => m.id === id)
  if (i >= 0) medicines.splice(i, 1)
  return mock({ ok: true })
}

/** TODO(backend): POST /api/admin/medicines/{id}/codes (rejects duplicates). */
export const linkCode = (id, code) => {
  const taken = medicines.some((m) => m.codes.includes(code))
  if (taken) return Promise.reject(new Error('duplicate'))
  byId(id)?.codes.push(code)
  return mock({ ok: true })
}

/** TODO(backend): real auth. Returns the signed-in admin. */
export const getCurrentAdmin = () => mock(adminUser, 0)
