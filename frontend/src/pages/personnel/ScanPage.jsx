import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import ScanProgress from '../../components/molecules/ScanProgress.jsx'
import CameraViewfinder from '../../components/organisms/CameraViewfinder.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { getScanSession } from '../../services/api.js'
import './personnel.css'

const MAX_PACKAGES = 5

export default function ScanPage() {
  const navigate = useNavigate()
  const { t } = useKiosk()
  const [slots, setSlots] = useState([])

  // TODO(scanner): replace with a live stream (WebSocket or polling) from services/scanner.py.
  useEffect(() => {
    getScanSession().then(setSlots)
  }, [])

  return (
    <div className="kiosk-page scan">
      <CameraViewfinder
        hint={t.scan.hint}
        slots={slots.map((s) => ({
          number: s.slot,
          status: s.status,
          label: s.medicine ? `${s.medicine.name} ${s.medicine.strength}` : null,
          box: s.box,
        }))}
      />
      <aside className="scan__side">
        <ScanProgress found={slots.length} max={MAX_PACKAGES} label={t.scan.found} hint={t.scan.limit} />
        <div className="scan__actions">
          <Button variant="primary" size="l" icon="next" fullWidth disabled={!slots.length} onClick={() => navigate('/personnel/results')}>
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
