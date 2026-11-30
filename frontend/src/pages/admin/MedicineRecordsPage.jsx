import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import StatusChip from '../../components/atoms/StatusChip.jsx'
import AdminHeader from '../../components/organisms/AdminHeader.jsx'
import DataTable from '../../components/organisms/DataTable.jsx'
import DeleteRecordModal from '../../components/organisms/modals/DeleteRecordModal.jsx'
import LinkCodeModal from '../../components/organisms/modals/LinkCodeModal.jsx'
import en from '../../i18n/en.js'
import { deleteMedicine, linkCode, listMedicineRecords } from '../../services/api.js'
import { formatDate, timeAgo } from '../../services/format.js'
import { linkErrorMessage } from './linkErrors.js'
import './admin.css'

const t = en
const r = t.admin.records

function recordChip(record) {
  if (record.status === 'draft') return <StatusChip status="scanning" size="s" label={r.draft} />
  if (record.lookAlikeIds.length) return <StatusChip status="lookalike" size="s" label={r.lasa} />
  return <StatusChip status="verified" size="s" label={t.status.verified} />
}

export default function MedicineRecordsPage() {
  const [data, setData] = useState({ records: [], total: 0, lastEdited: '' })
  const [modal, setModal] = useState(null) // { kind: 'delete' | 'link', record }
  const [linkError, setLinkError] = useState(null)
  const [pageError, setPageError] = useState(null)
  const navigate = useNavigate()

  const load = useCallback(
    () =>
      listMedicineRecords()
        .then(setData)
        .catch(() => setPageError(r.loadError)),
    [],
  )
  useEffect(() => {
    load()
  }, [load])

  const fullName = (rec) => `${rec.name} ${rec.strength} ${rec.form.toLowerCase()}`

  const columns = [
    { key: 'name', header: r.cols.medicine, render: (rec) => <span className="records__name">{rec.name}</span> },
    { key: 'strength', header: r.cols.strength, render: (rec) => `${rec.strength} · ${rec.form}` },
    { key: 'status', header: r.cols.status, render: recordChip },
    { key: 'codes', header: r.cols.codes, render: (rec) => rec.codes.length },
    { key: 'verified', header: r.cols.verified, render: (rec) => formatDate(rec.verifiedOn) ?? '—' },
    {
      key: 'actions',
      header: <span className="visually-hidden">{r.cols.actions}</span>,
      align: 'right',
      render: (rec) => (
        <span className="records__actions">
          <Button variant="text" size="s" icon="edit" iconOnly label={r.edit(rec.name)} onClick={() => navigate(`/admin/medicines/${rec.id}`)} />
          <Button variant="text" size="s" icon="link" iconOnly label={r.linkCode(rec.name)} onClick={() => setModal({ kind: 'link', record: rec })} />
          <Button variant="text" size="s" icon="trash" iconOnly label={r.delete(rec.name)} onClick={() => setModal({ kind: 'delete', record: rec })} />
        </span>
      ),
    },
  ]

  const close = () => {
    setModal(null)
    setLinkError(null)
  }

  return (
    <>
      <AdminHeader title={t.admin.nav.medicines} subtitle={r.subtitle(data.total, timeAgo(data.lastEdited) ?? '—')}>
        {/* TODO: Export has no mockup or spec yet (CSV? PDF?). */}
        <Button variant="ghost" size="s" icon="download">{r.export}</Button>
        <Button variant="primary" size="s" icon="plus" onClick={() => navigate('/admin/medicines/new')}>
          {r.add}
        </Button>
      </AdminHeader>
      <div className="admin-page">
        {pageError && <InlineAlert tone="error" size="s" title={pageError} />}
        <DataTable caption={t.admin.nav.medicines} columns={columns} rows={data.records} emptyText={r.empty} />
      </div>

      <DeleteRecordModal
        open={modal?.kind === 'delete'}
        recordName={modal && fullName(modal.record)}
        codeCount={modal?.record.codes.length ?? 0}
        strings={t.admin.deleteModal}
        cancelLabel={t.common.cancel}
        onCancel={close}
        onDelete={async () => {
          const id = modal.record.id
          close()
          setPageError(null)
          try {
            await deleteMedicine(id)
          } catch {
            setPageError(r.deleteError)
          }
          load()
        }}
      />
      <LinkCodeModal
        open={modal?.kind === 'link'}
        recordName={modal && fullName(modal.record)}
        strings={t.admin.linkModal}
        cancelLabel={t.common.cancel}
        error={linkError}
        onCancel={close}
        onLink={async (code, reset) => {
          try {
            await linkCode(modal.record.id, code)
            reset()
            close()
            load()
          } catch (err) {
            setLinkError(linkErrorMessage(err, t.admin.linkModal))
          }
        }}
      />
    </>
  )
}
