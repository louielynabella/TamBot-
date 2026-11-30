// The packages found on the scan screen, handed to the results screen.
// Kept in memory only (a page reload clears it): scans are never stored or linked to a patient.
let lastScan = []

export const saveScan = (slots) => {
  lastScan = slots
}

export const loadScan = () => lastScan
