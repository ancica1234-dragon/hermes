import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import InboxDashboard from './pages/InboxDashboard.jsx'
import EmailDetail from './pages/EmailDetail.jsx'

// ============================================================
// Hermes - AI Email Organizer
// No login required — reads directly from local HxStore.hxd
// ============================================================

export default function App() {
  return (
    <div className="d-flex">
      <Sidebar email="ana.k.bulloch@saic.com" onLogout={null} />
      <div className="flex-grow-1" style={{ minHeight: '100vh', overflow: 'auto', background: '#F3F4F8' }}>
        <Routes>
          <Route path="/"          element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<InboxDashboard />} />
          <Route path="/email/:id" element={<EmailDetail />} />
          <Route path="*"          element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </div>
    </div>
  )
}
