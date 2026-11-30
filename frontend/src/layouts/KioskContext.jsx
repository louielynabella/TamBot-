import { createContext, useContext } from 'react'

// Shared kiosk state: current language strings, power and the language picker.
// Provided by PersonnelLayout; pages read it with useKiosk().
export const KioskContext = createContext(null)

export function useKiosk() {
  const ctx = useContext(KioskContext)
  if (!ctx) throw new Error('useKiosk must be used inside PersonnelLayout')
  return ctx
}
