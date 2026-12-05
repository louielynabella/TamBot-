import { useEffect, useState } from 'react'
import { Outlet, useNavigate } from 'react-router-dom'

import AdminSidebar from '../components/organisms/AdminSidebar.jsx'
import en from '../i18n/en.js'
import { getCurrentAdmin } from '../services/api.js'
import './AdminLayout.css'

// Admin is English-only for now; the kiosk is the multilingual side.
const t = en

const NAV = [
  { to: 'medicines', icon: 'list', label: t.admin.nav.medicines },
  { to: 'look-alikes', icon: 'swap', label: t.admin.nav.lookAlikes },
  { to: 'kiosk-status', icon: 'monitor', label: t.admin.nav.kiosk },
  { to: 'activity', icon: 'activity', label: t.admin.nav.activity },
]

export default function AdminLayout() {
  const navigate = useNavigate()
  const [user, setUser] = useState(null)

  useEffect(() => {
    getCurrentAdmin().then(setUser)
  }, [])

  return (
    <div className="surface-admin admin">
      <AdminSidebar
        brand={t.brand}
        subtitle={t.admin.portal}
        items={NAV}
        navLabel={t.admin.nav.label}
        user={user}
        logoutLabel={t.admin.logout}
        themeLabels={{ light: t.common.lightMode, dark: t.common.darkMode }}
        onLogout={() => navigate('/login')}
      />
      <div className="admin__content">
        <Outlet />
      </div>
    </div>
  )
}
