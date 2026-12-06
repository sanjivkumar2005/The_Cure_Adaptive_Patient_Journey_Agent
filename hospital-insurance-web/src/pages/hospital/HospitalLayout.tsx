import { Routes, Route, Navigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Users,
  Calendar,
  Stethoscope,
  UserCog,
  ShieldPlus,
  Building2,
} from 'lucide-react'
import { PageLayout } from '../../components/layout/PageLayout'
import type { NavItem } from '../../components/layout/Sidebar'
import { DashboardPage } from './DashboardPage'
import { DoctorsPage } from './DoctorsPage'
import { HospitalProfilePage } from './HospitalProfilePage'
import { PatientsPage } from './PatientsPage'
import { PatientDetailPage } from './PatientDetailPage'
import { AppointmentsPage } from './AppointmentsPage'
import { AppointmentDetailPage } from './AppointmentDetailPage'
import { PrescriptionUploadPage } from './PrescriptionUploadPage'
import { HospitalInsurancePage } from './HospitalInsurancePage'
import { useCurrentPageTitle } from '../../hooks/useCurrentPageTitle'

const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', icon: LayoutDashboard, path: '/hospital/dashboard', roles: ['hospital_staff', 'doctor'] },
  { label: 'Doctors', icon: UserCog, path: '/hospital/doctors', roles: ['hospital_staff', 'doctor'] },
  { label: 'Patients', icon: Users, path: '/hospital/patients', roles: ['hospital_staff', 'doctor'] },
  { label: 'Appointments', icon: Calendar, path: '/hospital/appointments', roles: ['hospital_staff', 'doctor'] },
  { label: 'Prescriptions', icon: Stethoscope, path: '/hospital/prescriptions/upload', roles: ['hospital_staff', 'doctor'] },
  { label: 'Insurance Claims', icon: ShieldPlus, path: '/hospital/insurance', roles: ['hospital_staff', 'doctor'] },
  { label: 'Hospital Profile', icon: Building2, path: '/hospital/profile', roles: ['hospital_staff', 'doctor'] },
]

export function HospitalLayout() {
  const title = useCurrentPageTitle(NAV_ITEMS)

  return (
    <PageLayout title={title} navItems={NAV_ITEMS}>
      <Routes>
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="doctors" element={<DoctorsPage />} />
        <Route path="patients" element={<PatientsPage />} />
        <Route path="patients/:id" element={<PatientDetailPage />} />
        <Route path="appointments" element={<AppointmentsPage />} />
        <Route path="appointments/:id" element={<AppointmentDetailPage />} />
        <Route path="prescriptions/upload" element={<PrescriptionUploadPage />} />
        <Route path="insurance" element={<HospitalInsurancePage />} />
        <Route path="profile" element={<HospitalProfilePage />} />
      </Routes>
    </PageLayout>
  )
}
