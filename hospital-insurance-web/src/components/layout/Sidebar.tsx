import { NavLink } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { useAuth } from '../../hooks/useAuth'

export interface NavItem {
  label: string
  icon: LucideIcon
  path: string
  roles: string[]
}

interface SidebarProps {
  navItems: NavItem[]
  isOpen: boolean
  onClose: () => void
}

export function Sidebar({ navItems, isOpen, onClose }: SidebarProps) {
  const { user } = useAuth()
  const role = user?.role ?? ''

  const visible = navItems.filter((item) => item.roles.includes(role))

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/30 md:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar panel */}
      <aside
        className={`
          fixed top-0 left-0 z-30 h-full w-60 bg-white border-r border-gray-200 flex flex-col
          transform transition-transform duration-200
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
          md:static md:translate-x-0
        `}
      >
        {/* Logo */}
        <div className="flex items-center gap-2 px-5 py-4 border-b border-gray-100">
          <div className="w-7 h-7 rounded-lg bg-sky-500 flex items-center justify-center">
            <span className="text-white text-xs font-bold">TC</span>
          </div>
          <span className="text-sm font-semibold text-gray-900">THE CURE</span>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto py-3 px-3">
          {visible.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors mb-0.5 ${
                    isActive
                      ? 'bg-sky-50 text-sky-600 font-medium'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </NavLink>
            )
          })}
        </nav>
      </aside>
    </>
  )
}
