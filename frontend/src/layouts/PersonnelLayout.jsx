import { Outlet } from 'react-router-dom'
import HealthStatus from './HealthStatus.jsx'

// Kiosk shell (1280 × 800 touch). The real Kiosk top bar organism replaces this in Phase 2.
export default function PersonnelLayout() {
  return (
    <div className="layout layout--personnel">
      <header className="layout__bar">
        <strong>TamBot</strong>
        <HealthStatus />
      </header>
      <main className="layout__main">
        <Outlet />
      </main>
    </div>
  )
}
