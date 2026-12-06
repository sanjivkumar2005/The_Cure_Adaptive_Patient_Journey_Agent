import { NavLink } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { Activity, Building2, ShieldCheck } from 'lucide-react'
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
  const isHospital = role === 'hospital_staff' || role === 'doctor'

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-slate-900/40 backdrop-blur-sm md:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`
          fixed top-0 left-0 z-30 h-full w-64 bg-slate-900 text-slate-100 flex flex-col
          transform transition-transform duration-200 border-r border-slate-800
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
          md:static md:translate-x-0
        `}
      >
        {/* Brand */}
        <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-800">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-teal-500 flex items-center justify-center shadow-lg shadow-sky-500/20">
            <Activity className="w-5 h-5 text-white" />
          </div>
          <div className="min-w-0">
            <div className="text-sm font-bold tracking-wide text-white">THE CURE</div>
            <div className="text-[11px] text-teal-300/90 font-medium truncate">
              {isHospital ? 'Hospital Command' : 'Insurance Adjudication'}
            </div>
          </div>
        </div>

        {/* Organization Badge */}
        {user?.organization_name && (
          <div className="mx-3 mt-4 px-3 py-2.5 rounded-xl bg-slate-800/70 border border-slate-700/60 flex items-center gap-2.5">
            {isHospital ? (
              <Building2 className="w-4 h-4 text-sky-400 shrink-0" />
            ) : (
              <ShieldCheck className="w-4 h-4 text-teal-400 shrink-0" />
            )}
            <div className="min-w-0">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">
                {isHospital ? 'Hospital' : 'Insurer'}
              </div>
              <div className="text-xs font-semibold text-white truncate">
                {user.organization_name}
              </div>
            </div>
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {visible.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500/20 to-teal-500/15 text-white font-semibold border border-sky-500/30 shadow-sm'
                      : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0 text-sky-400" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        {/* Footer */}
        <div className="px-4 py-3 border-t border-slate-800 text-[11px] text-slate-400 flex items-center justify-between">
          <span>APJA Platform</span>
          <span className="inline-flex items-center gap-1 text-emerald-400">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            Live Sync
          </span>
        </div>
      </aside>
    </>
  )
}
