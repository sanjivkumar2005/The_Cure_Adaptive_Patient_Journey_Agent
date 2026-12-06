import { Menu, Bell, LogOut, RefreshCw } from 'lucide-react'
import { useLocation, useNavigate, Link } from 'react-router-dom'
import useAuthStore from '../../store/authStore'

interface TopBarProps {
  title: string
  onMenuToggle: () => void
  unreadCount?: number
  onBellClick?: () => void
  onRefresh?: () => void
}

export function TopBar({ title, onMenuToggle, unreadCount = 0, onBellClick, onRefresh }: TopBarProps) {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuthStore()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const segments = location.pathname.split('/').filter(Boolean)

  return (
    <header className="sticky top-0 z-10 bg-white/95 backdrop-blur border-b border-slate-200 px-4 md:px-6 py-3 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onMenuToggle}
          className="md:hidden p-1.5 rounded-lg text-slate-600 hover:bg-slate-100"
          aria-label="Toggle menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400 font-medium">
            {segments.slice(0, 2).map((seg, i) => (
              <span key={seg} className="flex items-center gap-1.5">
                {i > 0 && <span>/</span>}
                <Link
                  to={`/${segments.slice(0, i + 1).join('/')}`}
                  className="capitalize hover:text-sky-600 transition-colors"
                >
                  {seg}
                </Link>
              </span>
            ))}
          </div>
          <h1 className="text-lg font-bold text-slate-900 truncate">{title}</h1>
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        {onRefresh && (
          <button
            onClick={onRefresh}
            className="p-2 rounded-xl text-slate-500 hover:text-sky-600 hover:bg-sky-50 transition-colors"
            title="Refresh data"
            aria-label="Refresh"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        )}

        <button
          onClick={onBellClick}
          className="relative p-2 rounded-xl text-slate-500 hover:text-slate-800 hover:bg-slate-100 transition-colors"
          aria-label="Notifications"
        >
          <Bell className="w-5 h-5" />
          {unreadCount > 0 && (
            <span className="absolute top-1 right-1 w-4 h-4 bg-sky-600 text-white text-[10px] font-bold rounded-full flex items-center justify-center">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          )}
        </button>

        <div className="hidden sm:flex items-center gap-2 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-sky-600 to-teal-600 text-white text-xs font-bold flex items-center justify-center">
            {(user?.full_name || user?.email || 'U').slice(0, 2).toUpperCase()}
          </div>
          <div className="leading-tight">
            <div className="text-xs font-semibold text-slate-800 max-w-[140px] truncate">
              {user?.full_name || user?.email}
            </div>
            <div className="text-[11px] text-slate-500 capitalize">
              {(user?.role ?? '').replace(/_/g, ' ')}
            </div>
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-medium text-slate-600 hover:text-rose-600 hover:bg-rose-50 transition-colors"
          aria-label="Log out"
        >
          <LogOut className="w-4 h-4" />
          <span className="hidden sm:inline">Sign Out</span>
        </button>
      </div>
    </header>
  )
}
