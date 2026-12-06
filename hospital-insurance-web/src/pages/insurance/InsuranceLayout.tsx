import { Routes, Route, Navigate } from 'react-router-dom'
import {
  LayoutDashboard,
  FileText,
  Shield,
} from 'lucide-react'
import { PageLayout } from '../../components/layout/PageLayout'
import type { NavItem } from '../../components/layout/Sidebar'
import { DashboardPage } from './DashboardPage'
import { ClaimsPage } from './ClaimsPage'
import { ClaimDetailPage } from './ClaimDetailPage'
import { PoliciesPage } from './PoliciesPage'
import { useCurrentPageTitle } from '../../hooks/useCurrentPageTitle'

const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', icon: LayoutDashboard, path: '/insurance/dashboard', roles: ['insurance_staff'] },
  { label: 'Claims Review', icon: FileText, path: '/insurance/claims', roles: ['insurance_staff'] },
  { label: 'Members & Policies', icon: Shield, path: '/insurance/policies', roles: ['insurance_staff'] },
]

export function InsuranceLayout() {
  const title = useCurrentPageTitle(NAV_ITEMS)

  return (
    <PageLayout title={title} navItems={NAV_ITEMS}>
      <Routes>
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="claims" element={<ClaimsPage />} />
        <Route path="claims/:id" element={<ClaimDetailPage />} />
        <Route path="policies" element={<PoliciesPage />} />
      </Routes>
    </PageLayout>
  )
}
