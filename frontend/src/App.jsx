import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import PersonnelLayout from './layouts/PersonnelLayout.jsx'
import AdminLayout from './layouts/AdminLayout.jsx'
import LoginPage from './pages/LoginPage.jsx'

import SleepPage from './pages/personnel/SleepPage.jsx'
import WelcomePage from './pages/personnel/WelcomePage.jsx'
import HomePage from './pages/personnel/HomePage.jsx'
import ScanPage from './pages/personnel/ScanPage.jsx'
import ScanResultsPage from './pages/personnel/ScanResultsPage.jsx'
import AskPage from './pages/personnel/AskPage.jsx'
import MedicinePage from './pages/personnel/MedicinePage.jsx'
import SearchPage from './pages/personnel/SearchPage.jsx'

import MedicineRecordsPage from './pages/admin/MedicineRecordsPage.jsx'
import MedicineFormPage from './pages/admin/MedicineFormPage.jsx'
import LookAlikePairsPage from './pages/admin/LookAlikePairsPage.jsx'
import KioskStatusPage from './pages/admin/KioskStatusPage.jsx'
import ActivityLogPage from './pages/admin/ActivityLogPage.jsx'
import ComponentGallery from './pages/dev/ComponentGallery.jsx'

// Modals (look-alike, voice, language, idle, battery…) are not routes:
// they overlay the current page, so pages and layouts own them.
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/personnel" replace />} />
        <Route path="/login" element={<LoginPage />} />

        <Route path="/personnel" element={<PersonnelLayout />}>
          <Route index element={<Navigate to="sleep" replace />} />
          <Route path="sleep" element={<SleepPage />} />
          <Route path="welcome" element={<WelcomePage />} />
          <Route path="home" element={<HomePage />} />
          <Route path="scan" element={<ScanPage />} />
          <Route path="results" element={<ScanResultsPage />} />
          <Route path="medicine/:id" element={<MedicinePage />} />
          <Route path="medicine/:id/ask" element={<AskPage />} />
          <Route path="search" element={<SearchPage />} />
        </Route>

        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<Navigate to="medicines" replace />} />
          <Route path="medicines" element={<MedicineRecordsPage />} />
          {/* Different keys so going from "new" to the saved record's page starts a fresh form. */}
          <Route path="medicines/new" element={<MedicineFormPage key="new" />} />
          <Route path="medicines/:id" element={<MedicineFormPage key="edit" />} />
          <Route path="look-alikes" element={<LookAlikePairsPage />} />
          <Route path="kiosk-status" element={<KioskStatusPage />} />
          <Route path="activity" element={<ActivityLogPage />} />
        </Route>

        {/* Dev-only component review page; not linked from the UI */}
        {import.meta.env.DEV && <Route path="/dev/components" element={<ComponentGallery />} />}

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
