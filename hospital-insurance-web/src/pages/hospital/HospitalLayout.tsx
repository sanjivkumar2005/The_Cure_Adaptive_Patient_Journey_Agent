import { Routes, Route, Navigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  Calendar,
  Stethoscope,
} from 'lucide-react'
import { PageLayout } from '../../components/layout/PageLayout'
import type { NavItem } from '../../components/layout/Sidebar'
import { DashboardPage } from './DashboardPage'
import { PatientsPage } from './PatientsPage'
import { PatientDetailPage } from './PatientDetailPage'
import { AppointmentsPage } from './AppointmentsPage'
import { AppointmentDetailPage } from './AppointmentDetailPage'
import { PrescriptionUploadPage } from './PrescriptionUploadPage'
import { useCurrentPageTitle } from '../../hooks/useCurrentPageTitle'

const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', icon: LayoutDashboard, path: '/hospital/dashboard', roles: ['hospital_staff'] },
  { label: 'Patients', icon: Users, path: '/hospital/patients', roles: ['hospital_staff'] },
  { label: 'Appointments', icon: Calendar, path: '/hospital/appointments', roles: ['hospital_staff'] },
  { label: 'Prescriptions', icon: Stethoscope, path: '/hospital/prescriptions/upload', roles: ['hospital_staff'] },
]

export function HospitalLayout() {
  const title = useCurrentPageTitle(NAV_ITEMS)

  return (
    <PageLayout title={title} navItems={NAV_ITEMS}>
      <Routes>
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="patients" element={<PatientsPage />} />
        <Route path="patients/:id" element={<PatientDetailPage />} />
        <Route path="appointments" element={<AppointmentsPage />} />
        <Route path="appointments/:id" element={<AppointmentDetailPage />} />
        <Route path="prescriptions/upload" element={<PrescriptionUploadPage />} />
      </Routes>
    </PageLayout>
  )
}
