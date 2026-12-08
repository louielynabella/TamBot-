import { useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import Button from '../../components/atoms/Button.jsx'
import Tabs from '../../components/atoms/Tabs.jsx'
import Toggle from '../../components/atoms/Toggle.jsx'
import FormField from '../../components/molecules/FormField.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import AdminHeader from '../../components/organisms/AdminHeader.jsx'
import DeleteRecordModal from '../../components/organisms/modals/DeleteRecordModal.jsx'
import LinkCodeModal from '../../components/organisms/modals/LinkCodeModal.jsx'
import en from '../../i18n/en.js'
import {
  createMedicine,
  deleteMedicine,
  fieldErrors,
  getGlossary,
  getMedicineRecord,
  linkCode,
  listMedicineRecords,
  unlinkCode,
  updateMedicine,
} from '../../services/api.js'
import { formatDate, timeAgo } from '../../services/format.js'
import AiDraft from './AiDraft.jsx'
import FdaLookup from './FdaLookup.jsx'
import { missingTerms } from './glossaryHints.js'
import LookAlikeEditor from './LookAlikeEditor.jsx'
import { linkErrorMessage } from './linkErrors.js'
import './admin.css'

const t = en
const f = t.admin.form

const LANGS = ['en', 'fil', 'ceb']
const TEXT_KEYS = ['uses', 'howToTake', 'precautions', 'sideEffects', 'storage']
const REQUIRED = ['displayName', 'genericName', 'strength', 'dosageForm']

const emptyTexts = () => Object.fromEntries(LANGS.map((l) => [l, Object.fromEntries(TEXT_KEYS.map((k) => [k, '']))]))

const EMPTY_FORM = {
  displayName: '',
  genericName: '',
  brandName: '',
  strength: '',
  dosageForm: '',
  status: 'draft',
  verifiedBy: 'Pharmacy',
  texts: emptyTexts(),
  lookAlikes: [],
}

/** API record -> form state (the API uses short names like `name`/`form`). */
function toForm(rec) {
  return {
    displayName: rec.name,
    genericName: rec.generic,
    brandName: rec.brand ?? '',
    strength: rec.strength,
    dosageForm: rec.form,
    status: rec.status,
    verifiedBy: rec.verifiedBy ?? 'Pharmacy',
    texts: rec.texts,
    lookAlikes: rec.lookAlikes,
  }
}

/** Same rules the backend checks, so most mistakes show before anything is sent. */
function validate(form) {
  const errors = {}
  for (const key of REQUIRED) if (!form[key].trim()) errors[key] = 'required'
  if (form.status === 'verified' && !form.texts.en.uses.trim()) errors['texts.en.uses'] = 'required_for_verified'
  return errors
}

export default function MedicineFormPage() {
  const { id } = useParams() // undefined on /admin/medicines/new
  const isNew = id === undefined
  const navigate = useNavigate()
  const { state } = useLocation()

  const [form, setForm] = useState(EMPTY_FORM)
  const [record, setRecord] = useState(null) // last saved copy: codes, dates
  const [candidates, setCandidates] = useState([])
  const [candidateQuery, setCandidateQuery] = useState('')
  const [lang, setLang] = useState('en')
  const [errors, setErrors] = useState({})
  const [notice, setNotice] = useState(state?.notice ?? null) // 'created' | 'saved' | 'fixErrors' | 'saveError' | 'loadError' | 'deleteError'
  const [saving, setSaving] = useState(false)
  const [drafting, setDrafting] = useState(false) // the AI is writing
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [linkOpen, setLinkOpen] = useState(false)
  const [linkError, setLinkError] = useState(null)
  const [terms, setTerms] = useState([]) // medical word list, for hints in the FIL / CEB tabs
  const [fdaPicked, setFdaPicked] = useState(null) // registration number the form was filled from

  useEffect(() => {
    let current = true
    getGlossary()
      .then((g) => current && setTerms(g.terms))
      .catch(() => {}) // no hints is fine: the form still works
    if (!isNew) {
      getMedicineRecord(id)
        .then((rec) => {
          if (!current) return
          setRecord(rec)
          setForm(toForm(rec))
        })
        .catch(() => current && setNotice('loadError'))
    }
    return () => {
      current = false
    }
  }, [id, isNew])

  // Look-alike choices: the records matching the picker's search box (there can be thousands).
  useEffect(() => {
    let current = true
    const timer = setTimeout(() => {
      listMedicineRecords({ q: candidateQuery })
        .then((d) => current && setCandidates(d.records))
        .catch(() => {})
    }, 250)
    return () => {
      current = false
      clearTimeout(timer)
    }
  }, [candidateQuery])

  const set = (key, value) => setForm((prev) => ({ ...prev, [key]: value }))
  const setText = (key, value) => setForm((prev) => ({ ...prev, texts: { ...prev.texts, [lang]: { ...prev.texts[lang], [key]: value } } }))
  const errorFor = (key) => (errors[key] ? f.errors[errors[key]] ?? f.errors.invalid : null)

  const showErrors = (errs) => {
    setErrors(errs)
    setNotice('fixErrors')
    // Jump to the language tab that holds the first text error, so the admin can see it.
    const textError = Object.keys(errs).find((k) => k.startsWith('texts.'))
    if (textError) setLang(textError.split('.')[1])
  }

  const save = async () => {
    const errs = validate(form)
    if (Object.keys(errs).length) return showErrors(errs)
    setSaving(true)
    setErrors({})
    setNotice(null)
    const payload = { ...form, lookAlikes: form.lookAlikes.map(({ id: otherId, kind }) => ({ id: otherId, kind })) }
    try {
      if (isNew) {
        const created = await createMedicine(payload)
        // Go to the edit page so barcodes can be linked straight away.
        navigate(`/admin/medicines/${created.id}`, { replace: true, state: { notice: 'created' } })
      } else {
        const saved = await updateMedicine(id, payload)
        setRecord(saved)
        setForm(toForm(saved))
        setNotice('saved')
      }
    } catch (err) {
      const errs = fieldErrors(err)
      if (Object.keys(errs).length) showErrors(errs)
      else setNotice('saveError')
    } finally {
      setSaving(false)
    }
  }

  // Fill the details from an FDA-registered product. The display name is only filled when empty,
  // because the admin may already have typed it with tall-man capitals (e.g. predniSONE).
  const onFdaPick = (p) => {
    setForm((prev) => ({
      ...prev,
      displayName: prev.displayName || p.generic,
      genericName: p.generic,
      brandName: p.brand,
      strength: p.strength,
      dosageForm: p.form,
    }))
    setFdaPicked(p.registrationNumber)
  }

  // Put an AI draft in the form: empty boxes only, and back to "draft" so a person must verify it again.
  // Returns the names of the boxes the backend's checks want looked at first.
  const onDraft = ({ texts, warnings }) => {
    const filled = new Set()
    const merged = structuredClone(form.texts)
    for (const l of LANGS) {
      for (const key of TEXT_KEYS) {
        if (merged[l][key].trim() || !texts[l][key]) continue
        merged[l][key] = texts[l][key]
        filled.add(`texts.${l}.${key}`)
      }
    }
    const flagged = Object.entries(warnings).filter(([box]) => filled.has(box))
    // The form can't be edited while the AI writes, so `form` is still the current one.
    setForm((prev) => ({ ...prev, status: 'draft', texts: merged }))
    setErrors(Object.fromEntries(flagged))
    setNotice(null)
    return flagged.map(([box]) => {
      const [, l, key] = box.split('.')
      return `${f.languages[l]} – ${f.fields[key]}`
    })
  }

  const onLink = async (code, reset) => {
    try {
      const { codes } = await linkCode(id, code)
      setRecord((r) => ({ ...r, codes }))
      reset()
      setLinkOpen(false)
      setLinkError(null)
    } catch (err) {
      setLinkError(linkErrorMessage(err, t.admin.linkModal))
    }
  }

  const onUnlink = async (code) => {
    await unlinkCode(id, code)
    setRecord((r) => ({ ...r, codes: r.codes.filter((c) => c !== code) }))
  }

  const onDelete = async () => {
    setDeleteOpen(false)
    setSaving(true) // no saving (or deleting twice) while the delete is running
    setNotice(null)
    try {
      await deleteMedicine(id)
      navigate('/admin/medicines', { replace: true })
    } catch {
      setNotice('deleteError')
      setSaving(false)
    }
  }

  const verified = form.status === 'verified'
  const others = candidates.filter((c) => String(c.id) !== id)
  const title = isNew ? f.addTitle : f.editTitle(record?.name ?? '')
  const subtitle = isNew ? f.addSubtitle : record && f.editSubtitle(timeAgo(record.updatedAt))
  const NOTICE_TONE = { created: 'success', saved: 'success', fixErrors: 'error', saveError: 'error', loadError: 'error', deleteError: 'error' }

  return (
    <>
      <AdminHeader title={title} subtitle={subtitle}>
        <Button variant="ghost" size="s" icon="back" onClick={() => navigate('/admin/medicines')}>
          {f.back}
        </Button>
        {!isNew && (
          <Button variant="danger" size="s" icon="trash" disabled={saving || drafting || !record} onClick={() => setDeleteOpen(true)}>
            {t.admin.deleteModal.delete}
          </Button>
        )}
        <Button variant="primary" size="s" icon="tick" disabled={saving || drafting || notice === 'loadError'} onClick={save}>
          {saving ? f.saving : f.save}
        </Button>
      </AdminHeader>

      <form
        className="admin-page med-form"
        inert={drafting ? '' : undefined} // React 18 needs a string here
        noValidate
        onSubmit={(e) => {
          e.preventDefault()
          if (!saving && !drafting) save()
        }}
      >
        {notice && <InlineAlert tone={NOTICE_TONE[notice]} size="s" title={f[notice]} />}

        {isNew && (
          <section className="med-form__section">
            <h2 className="med-form__heading">{f.fda.heading}</h2>
            <FdaLookup strings={f.fda} onPick={onFdaPick} />
            {fdaPicked && <InlineAlert tone="info" size="s" title={f.fda.filled(fdaPicked)} />}
          </section>
        )}

        <section className="med-form__section">
          <h2 className="med-form__heading">{f.sections.details}</h2>
          <div className="med-form__grid">
            <FormField label={f.fields.displayName} hint={f.fields.displayNameHint} error={errorFor('displayName')} value={form.displayName} onChange={(e) => set('displayName', e.target.value)} maxLength={120} />
            <FormField label={f.fields.genericName} hint={f.fields.genericNameHint} error={errorFor('genericName')} value={form.genericName} onChange={(e) => set('genericName', e.target.value)} maxLength={120} />
            <FormField label={f.fields.brandName} error={errorFor('brandName')} value={form.brandName} onChange={(e) => set('brandName', e.target.value)} maxLength={120} />
            <FormField label={f.fields.strength} hint={f.fields.strengthHint} error={errorFor('strength')} value={form.strength} onChange={(e) => set('strength', e.target.value)} maxLength={60} />
            <FormField label={f.fields.dosageForm} error={errorFor('dosageForm')} value={form.dosageForm} onChange={(e) => set('dosageForm', e.target.value)} list="dosage-forms" maxLength={60} />
            <datalist id="dosage-forms">
              {f.dosageForms.map((d) => (
                <option key={d} value={d} />
              ))}
            </datalist>
          </div>
        </section>

        <section className="med-form__section">
          <h2 className="med-form__heading">{f.sections.status}</h2>
          <Toggle checked={verified} label={f.verified} onChange={(on) => set('status', on ? 'verified' : 'draft')} />
          <p className="form-field__hint">{verified ? f.verifiedNote(formatDate(record?.verifiedOn)) : f.draftNote}</p>
          {verified && (
            <div className="med-form__grid">
              <FormField label={f.fields.verifiedBy} hint={f.fields.verifiedByHint} value={form.verifiedBy} onChange={(e) => set('verifiedBy', e.target.value)} maxLength={120} />
            </div>
          )}
        </section>

        <section className="med-form__section">
          <h2 className="med-form__heading">{f.sections.text}</h2>
          {record?.labelSource && (
            <InlineAlert tone="warning" size="s" title={f.labelSource(record.labelSource.name)}>
              {f.labelLink} dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={record.labelSource.setId}
            </InlineAlert>
          )}
          <AiDraft
            form={form}
            strings={f.ai}
            hasEmpty={LANGS.some((l) => TEXT_KEYS.some((key) => !form.texts[l][key].trim()))}
            busy={drafting}
            disabled={saving || (!isNew && !record)}
            onBusy={setDrafting}
            onDraft={onDraft}
          />
          <Tabs size="s" label={f.sections.text} tabs={LANGS.map((l) => ({ id: l, label: f.languages[l] }))} value={lang} onChange={setLang} />
          <p className="form-field__hint">{lang === 'en' ? f.textHint : f.translationHint}</p>
          <div role="tabpanel" id={`panel-${lang}`} aria-labelledby={`tab-${lang}`} className="med-form__texts">
            {TEXT_KEYS.map((key) => {
              // In the FIL / CEB tabs: the word-list term for each medical word the English text uses.
              const suggest = lang === 'en' ? [] : missingTerms(terms, form.texts.en[key], form.texts[lang][key], lang)
              return (
                <FormField
                  key={`${lang}-${key}`}
                  as="textarea"
                  rows={3}
                  label={f.fields[key]}
                  lang={lang === 'en' ? undefined : lang}
                  hint={suggest.length ? f.glossary.useTerms(suggest) : null}
                  error={errorFor(`texts.${lang}.${key}`)}
                  value={form.texts[lang][key]}
                  onChange={(e) => setText(key, e.target.value)}
                  maxLength={4000}
                />
              )
            })}
          </div>
        </section>

        <section className="med-form__section">
          <h2 className="med-form__heading">{f.sections.lookAlikes}</h2>
          <LookAlikeEditor value={form.lookAlikes} candidates={others} query={candidateQuery} onQuery={setCandidateQuery} strings={f} error={errorFor('lookAlikes')} onChange={(v) => set('lookAlikes', v)} />
        </section>

        <section className="med-form__section">
          <h2 className="med-form__heading">{f.sections.codes}</h2>
          {isNew ? (
            <p className="med-form__empty">{f.codesSaveFirst}</p>
          ) : (
            <div className="med-form__list">
              {record?.codes.length === 0 && <p className="med-form__empty">{f.codesEmpty}</p>}
              {record?.codes.map((code) => (
                <div key={code} className="med-form__row">
                  <span className="med-form__row-name med-form__code">{code}</span>
                  <Button variant="text" size="s" icon="x" iconOnly label={f.codeRemove(code)} onClick={() => onUnlink(code)} />
                </div>
              ))}
              <div>
                <Button variant="secondary" size="s" icon="link" disabled={!record} onClick={() => setLinkOpen(true)}>
                  {f.linkCode}
                </Button>
              </div>
            </div>
          )}
        </section>
      </form>

      <DeleteRecordModal
        open={deleteOpen}
        recordName={record ? `${record.name} ${record.strength} ${record.form.toLowerCase()}` : ''}
        codeCount={record?.codes.length ?? 0}
        strings={t.admin.deleteModal}
        cancelLabel={t.common.cancel}
        onCancel={() => setDeleteOpen(false)}
        onDelete={onDelete}
      />
      <LinkCodeModal
        open={linkOpen}
        recordName={record ? `${record.name} ${record.strength}` : ''}
        strings={t.admin.linkModal}
        cancelLabel={t.common.cancel}
        error={linkError}
        onCancel={() => {
          setLinkOpen(false)
          setLinkError(null)
        }}
        onLink={onLink}
      />
    </>
  )
}
