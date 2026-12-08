import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import ResultCard from '../../components/molecules/ResultCard.jsx'
import LookAlikeModal from '../../components/organisms/modals/LookAlikeModal.jsx'
import NotRegisteredModal from '../../components/organisms/modals/NotRegisteredModal.jsx'
import { useKiosk } from '../../layouts/KioskContext.jsx'
import { getMedicine } from '../../services/api.js'
import { loadScan } from '../../services/scanSession.js'
import './personnel.css'

export default function ScanResultsPage() {
  const navigate = useNavigate()
  const { t } = useKiosk()
  const [slots] = useState(loadScan) // packages found on the scan screen
  const [modal, setModal] = useState(null) // { kind: 'lookalike' | 'notfound', slot, ... }

  const openMedicine = (id) => navigate(`/personnel/medicine/${id}`, { state: { from: 'results' } })

  // Look-alikes and unknown codes must pass through a safety modal before anything else.
  const open = async (slot) => {
    if (slot.status === 'notfound') return setModal({ kind: 'notfound', slot })
    if (slot.status === 'lookalike') {
      const full = await getMedicine(slot.medicine.id)
      return setModal({ kind: 'lookalike', slot, confuseWith: full.lookAlikes[0] })
    }
    openMedicine(slot.medicine.id)
  }

  const needsCheck = slots.filter((s) => s.status === 'lookalike').length
  const notRegistered = slots.filter((s) => s.status === 'notfound').length

  // Opened directly, or the in-memory scan was cleared by a reload: start a new scan.
  if (!slots.length) return <Navigate to="/personnel/scan" replace />

  return (
    <div className="kiosk-page results">
      <div>
        <h1 className="t-h1">{t.results.title(slots.length)}</h1>
        <div className="results__summary">
          {needsCheck > 0 && <StatusChip status="lookalike" size="s" label={t.results.needsCheck(needsCheck)} />}
          {notRegistered > 0 && <StatusChip status="notfound" size="s" label={t.results.notRegistered(notRegistered)} />}
        </div>
      </div>

      <div className="results__grid">
        {slots.map((s) => (
          <ResultCard
            key={s.slot}
            number={s.slot}
            status={s.status}
            statusLabel={t.status[s.status]}
            name={s.medicine?.name ?? t.results.notRegisteredName}
            strength={s.medicine?.strength}
            form={s.medicine?.form}
            code={s.medicine ? null : s.code}
            openLabel={t.common.open}
            onOpen={() => open(s)}
          />
        ))}
      </div>

      <div className="kiosk-actions">
        <Button variant="secondary" size="l" icon="scan" onClick={() => navigate('/personnel/scan')}>
          {t.results.scanAgain}
        </Button>
        <Button variant="primary" size="l" icon="tick" onClick={() => navigate('/personnel/home')}>
          {t.common.done}
        </Button>
      </div>

      <LookAlikeModal
        open={modal?.kind === 'lookalike'}
        scanned={modal?.slot.medicine}
        confuseWith={modal?.confuseWith}
        strings={t.modals.lookAlike}
        cancelLabel={t.common.cancel}
        onCancel={() => setModal(null)}
        onConfirm={() => openMedicine(modal.slot.medicine.id)}
      />
      <NotRegisteredModal
        open={modal?.kind === 'notfound'}
        slot={modal?.slot.slot}
        code={modal?.slot.code}
        strings={t.modals.notRegistered}
        okLabel={t.common.ok}
        onSearch={() => navigate('/personnel/search')}
        onOk={() => setModal(null)}
      />
    </div>
  )
}
