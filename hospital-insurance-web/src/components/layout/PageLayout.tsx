import { useState } from 'react'
import type { NavItem } from './Sidebar'
import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { useNotifications } from '../../hooks/useNotifications'
import { NotificationPanel } from '../notifications/NotificationPanel'

interface PageLayoutProps {
  title: string
  description?: string
  navItems: NavItem[]
  children: React.ReactNode
}

export function PageLayout({ title, description, navItems, children }: PageLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const { unreadCount, refetch } = useNotifications()

  const handleRefresh = () => {
    setRefreshKey((k) => k + 1)
    refetch()
  }

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden">
      <Sidebar
        navItems={navItems}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopBar
          title={title}
          onMenuToggle={() => setSidebarOpen(true)}
          unreadCount={unreadCount}
          onBellClick={() => setNotifOpen(true)}
          onRefresh={handleRefresh}
        />

        <main key={refreshKey} className="flex-1 overflow-y-auto p-4 md:p-6">
          <div className="max-w-7xl mx-auto">
            {description && (
              <p className="text-sm text-slate-500 mb-4">{description}</p>
            )}
            {children}
          </div>
        </main>
      </div>

      <NotificationPanel isOpen={notifOpen} onClose={() => setNotifOpen(false)} />
    </div>
  )
}
