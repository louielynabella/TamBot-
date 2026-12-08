import { useState } from 'react'
import Button from '../../components/atoms/Button.jsx'
import FormField from '../../components/molecules/FormField.jsx'
import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import { ApiError, draftMedicineText } from '../../services/api.js'

/**
 * "Draft with AI" in the medicine form: asks the backend (Gemini) for the explanation texts.
 * onDraft(reply) puts the reply in the form and returns the names of the boxes to check first.
 * hasEmpty: whether any explanation box is empty (the AI never overwrites text).
 */
export default function AiDraft({ form, strings, hasEmpty, busy, disabled, onBusy, onDraft }) {
  const [leaflet, setLeaflet] = useState('')
  const [error, setError] = useState(null)
  const [done, setDone] = useState(null) // { model, fromMemory, warned: [box names] }

  const run = async () => {
    setError(null)
    setDone(null)
    if (![form.genericName, form.strength, form.dosageForm].every((v) => v.trim())) return setError(strings.needDetails)
    if (!hasEmpty) return setError(strings.nothingEmpty)
    onBusy(true)
    try {
      const { displayName, genericName, brandName, strength, dosageForm, texts } = form
      const reply = await draftMedicineText({ displayName, genericName, brandName, strength, dosageForm, english: texts.en, leaflet })
      setDone({ model: reply.model, fromMemory: !leaflet.trim(), warned: onDraft(reply) })
    } catch (err) {
      // No ApiError: the request never reached our own backend.
      setError(err instanceof ApiError ? strings.errors[err.detail?.error] ?? strings.errors.ai_failed : strings.unreachable)
    } finally {
      onBusy(false)
    }
  }

  return (
    <div className="med-form__list">
      <FormField as="textarea" rows={4} label={strings.label} hint={strings.hint} value={leaflet} onChange={(e) => setLeaflet(e.target.value)} maxLength={60000} />
      <div>
        <Button variant="secondary" size="s" icon="sparkles" disabled={busy || disabled} onClick={run}>
          {busy ? strings.working : strings.button}
        </Button>
      </div>
      <p className="form-field__hint">{strings.note}</p>
      {error && <InlineAlert tone="error" size="s" title={error} />}
      {done && (
        <InlineAlert tone="warning" size="s" title={strings.done}>
          <p>{strings.doneBody}</p>
          <p>{strings.writtenBy(done.model)}</p>
          {done.fromMemory && <p>{strings.fromMemory}</p>}
          {done.warned.length > 0 && <p>{strings.warned(done.warned.join(', '))}</p>}
        </InlineAlert>
      )}
    </div>
  )
}
