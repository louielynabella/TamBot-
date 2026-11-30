import { NavLink, Outlet } from 'react-router-dom'
import HealthStatus from './HealthStatus.jsx'

const NAV = [
  { to: 'medicines', label: 'Medicine records' },
  { to: 'look-alikes', label: 'Look-alike pairs' },
  { to: 'kiosk-status', label: 'Kiosk status' },
  { to: 'activity', label: 'Activity log' },
]

// Admin shell (sidebar + content). The Admin sidebar/header organisms replace this in Phase 2.
export default function AdminLayout() {
  return (
    <div className="layout layout--admin">
      <nav className="layout__sidebar">
        <strong>TamBot Admin</strong>
        {NAV.map((item) => (
          <NavLink key={item.to} to={item.to}>
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div>
        <header className="layout__bar">
          <HealthStatus />
        </header>
        <main className="layout__main">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
