import { useNavigate } from 'react-router-dom'
import Button from '../components/atoms/Button.jsx'
import Icon from '../components/atoms/Icon.jsx'
import FormField from '../components/molecules/FormField.jsx'
import InlineAlert from '../components/molecules/InlineAlert.jsx'
import en from '../i18n/en.js'
import './admin/admin.css'

const t = en.admin.login

// No mockup: assembled from existing admin components only. Kiosk staff never sign in.
export default function LoginPage() {
  const navigate = useNavigate()

  const submit = (e) => {
    e.preventDefault()
    // TODO(auth): POST /api/auth/login, store the session, then redirect.
    navigate('/admin')
  }

  return (
    <div className="surface-admin login">
      <form className="login__card" onSubmit={submit}>
        <Icon name="lock" size={28} />
        <h1 className="t-h3">{t.title}</h1>
        <FormField label={t.username} name="username" autoComplete="username" />
        <FormField label={t.password} name="password" type="password" autoComplete="current-password" />
        <Button type="submit" variant="primary" size="m" fullWidth>
          {t.submit}
        </Button>
        <InlineAlert tone="info" size="s" title={t.note} />
      </form>
    </div>
  )
}
