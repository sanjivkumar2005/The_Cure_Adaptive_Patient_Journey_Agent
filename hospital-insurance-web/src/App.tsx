import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { LoginPage } from './pages/auth/LoginPage'
import { ProtectedRoute } from './components/layout/ProtectedRoute'

const RegisterPage = lazy(() =>
  import('./pages/auth/RegisterPage').then((m) => ({ default: m.RegisterPage }))
)
const HospitalLayout = lazy(() =>
  import('./pages/hospital/HospitalLayout').then((m) => ({ default: m.HospitalLayout }))
)
const InsuranceLayout = lazy(() =>
  import('./pages/insurance/InsuranceLayout').then((m) => ({ default: m.InsuranceLayout }))
)

function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div className="flex items-center justify-center h-screen">Loading…</div>}>
        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/hospital/*"
            element={
              <ProtectedRoute requiredRole="hospital_staff">
                <HospitalLayout />
              </ProtectedRoute>
            }
          />
          <Route
            path="/insurance/*"
            element={
              <ProtectedRoute requiredRole="insurance_staff">
                <InsuranceLayout />
              </ProtectedRoute>
            }
          />
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}

export default App
