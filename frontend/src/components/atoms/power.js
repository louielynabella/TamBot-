// Thresholds match the sheet: 24% shows "low", 6% shows "critical".
export const LOW_BATTERY = 25
export const CRITICAL_BATTERY = 10

export function powerLevel({ pluggedIn, percent }) {
  if (pluggedIn) return 'mains'
  if (percent <= CRITICAL_BATTERY) return 'critical'
  if (percent <= LOW_BATTERY) return 'low'
  return 'battery'
}
