import InlineAlert from '../../components/molecules/InlineAlert.jsx'
import AdminHeader from '../../components/organisms/AdminHeader.jsx'
import en from '../../i18n/en.js'
import './admin.css'

/** Shell for admin screens that have a sidebar entry but no mockup yet. */
export default function AdminPlaceholder({ title }) {
  return (
    <>
      <AdminHeader title={title} />
      <div className="admin-page">
        <InlineAlert tone="info" size="s" title={en.admin.placeholder.title}>
          {en.admin.placeholder.body}
        </InlineAlert>
      </div>
    </>
  )
}
