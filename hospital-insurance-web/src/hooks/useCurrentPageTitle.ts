import { useLocation } from 'react-router-dom'
import type { NavItem } from '../components/layout/Sidebar'

export function useCurrentPageTitle(navItems: NavItem[]): string {
  const { pathname } = useLocation()
  const match = navItems.find((item) => pathname.startsWith(item.path))
  return match?.label ?? 'THE CURE'
}
