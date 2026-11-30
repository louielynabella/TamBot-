import { useEffect, useState } from 'react'
import { getHealth } from '../services/api.js'

// Phase 1 check that the frontend reaches the backend. Replaced by the real top bar in Phase 2.
export default function HealthStatus() {
  const [state, setState] = useState({ label: 'Checking backend…' })

  useEffect(() => {
    getHealth()
      .then((data) => setState({ label: `Backend: ${data.status}`, ok: true }))
      .catch((err) => setState({ label: `Backend unreachable (${err.message})`, ok: false }))
  }, [])

  return (
    <span className={`health ${state.ok === false ? 'health--down' : ''}`} role="status">
      {state.label}
    </span>
  )
}
