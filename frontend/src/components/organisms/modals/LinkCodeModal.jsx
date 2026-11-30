import { useState } from 'react'
import Icon from '../../atoms/Icon.jsx'
import FormField from '../../molecules/FormField.jsx'
import Modal from '../Modal.jsx'
import './modals.css'

const GTIN_13 = /^\d{13}$/

/**
 * Admin. A USB barcode scanner types like a keyboard, so the input catches scans too.
 * onLink(code) may reject; `error` shows the backend's message (e.g. duplicate).
 */
export default function LinkCodeModal({ open, recordName, strings, cancelLabel, error, onCancel, onLink }) {
  const [code, setCode] = useState('')
  const [touched, setTouched] = useState(false)
  const valid = GTIN_13.test(code)

  const reset = () => {
    setCode('')
    setTouched(false)
  }

  const submit = () => {
    setTouched(true)
    if (valid) onLink(code, reset)
  }

  return (
    <Modal
      open={open}
      size="admin"
      width="s"
      tone="info"
      icon="scan"
      title={strings.title}
      description={strings.to(recordName)}
      onDismiss={() => {
        reset()
        onCancel()
      }}
      actions={[
        {
          label: cancelLabel,
          variant: 'ghost',
          onClick: () => {
            reset()
            onCancel()
          },
        },
        { label: strings.link, variant: 'primary', icon: 'link', onClick: submit },
      ]}
    >
      <div className="scan-drop">
        <Icon name="scan" size={28} />
        <p className="scan-drop__title">{strings.scanPrompt}</p>
        <p className="scan-drop__sub">{strings.scanOr}</p>
      </div>
      <FormField
        label={strings.label}
        hint={strings.hint}
        error={(touched && !valid && strings.invalid) || error}
        inputMode="numeric"
        autoComplete="off"
        value={code}
        onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
        onKeyDown={(e) => e.key === 'Enter' && submit()}
      />
    </Modal>
  )
}
