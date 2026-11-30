import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import ScanProgress from '../../components/molecules/ScanProgress.jsx'
import CameraViewfinder from '../../components/organisms/CameraViewfinder.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { scanFrame, scanPreviewUrl } from '../../services/api.js'
import { saveScan } from '../../services/scanSession.js'
import './personnel.css'

const MAX_PACKAGES = 5
const POLL_MS = 600 // ask the backend to read the camera about twice a second

/** Add codes not seen before, numbered in the order they first appeared (max 5). */
function addNewPackages(found, slots) {
  const next = [...found]
  for (const s of slots) {
    if (next.length >= MAX_PACKAGES) break
    if (next.some((f) => f.code === s.code)) continue
    next.push({ ...s, slot: next.length + 1 })
  }
  return next.length === found.length ? found : next // same array = no re-render
}

export default function ScanPage() {
  const navigate = useNavigate()
  const { t } = useKiosk()
  const [found, setFound] = useState([]) // every package seen since this screen opened
  const [boxes, setBoxes] = useState({}) // code -> box, only for codes in the latest frame
  const [aspect, setAspect] = useState(null) // camera frame width / height
  const [error, setError] = useState(null) // camera_unavailable | barcode_reader_unavailable | failed
  const [preview, setPreview] = useState({ key: 0, ok: true })
  const hadError = useRef(false)

  // A box can be missed in one frame (glare, hand in the way), so packages are collected
  // across frames: once found, a package stays in the list even if its box disappears.
  useEffect(() => {
    let stopped = false
    let timer
    const tick = async () => {
      try {
        const { frame, slots } = await scanFrame()
        if (stopped) return
        setAspect(frame.width / frame.height)
        setBoxes(Object.fromEntries(slots.map((s) => [s.code, s.box])))
        setFound((prev) => addNewPackages(prev, slots))
        setError(null)
        // Camera came back (e.g. plugged in again): reload the preview stream too.
        if (hadError.current) setPreview((p) => ({ key: p.key + 1, ok: true }))
        hadError.current = false
      } catch (err) {
        if (stopped) return
        setError(err.detail?.error ?? 'failed')
        hadError.current = true
      }
      if (!stopped) timer = setTimeout(tick, POLL_MS)
    }
    tick()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [])

  const seeResults = () => {
    saveScan(found)
    navigate('/personnel/results')
  }

  return (
    <div className="kiosk-page scan">
      <CameraViewfinder
        hint={error ? null : t.scan.hint}
        aspect={aspect}
        slots={found
          .filter((s) => boxes[s.code])
          .map((s) => ({
            number: s.slot,
            status: s.status,
            label: s.medicine ? `${s.medicine.name} ${s.medicine.strength}` : t.status.notfound,
            box: boxes[s.code],
          }))}
      >
        {preview.ok && !error && <img key={preview.key} src={scanPreviewUrl} alt="" onError={() => setPreview((p) => ({ ...p, ok: false }))} />}
      </CameraViewfinder>
      <aside className="scan__side">
        <ScanProgress found={found.length} max={MAX_PACKAGES} label={t.scan.found} hint={t.scan.limit} />
        {error && <InlineAlert tone="error" title={t.scan.errors[error] ?? t.scan.errors.failed} />}
        <div className="scan__actions">
          <Button variant="primary" size="l" icon="next" fullWidth disabled={!found.length} onClick={seeResults}>
            {t.scan.seeResults}
          </Button>
          <Button variant="ghost" size="l" fullWidth onClick={() => navigate('/personnel/home')}>
            {t.common.cancel}
          </Button>
        </div>
      </aside>
    </div>
  )
}
