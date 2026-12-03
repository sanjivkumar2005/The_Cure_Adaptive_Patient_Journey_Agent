import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { LoginPage } from './pages/auth/LoginPage'
import { RegisterPage } from './pages/auth/RegisterPage'
import { HospitalLayout } from './pages/hospital/HospitalLayout'
import { InsuranceLayout } from './pages/insurance/InsuranceLayout'
import { ProtectedRoute } from './components/layout/ProtectedRoute'

function App() {
  return (
    <BrowserRouter>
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
    </BrowserRouter>
  )
}

export default App
