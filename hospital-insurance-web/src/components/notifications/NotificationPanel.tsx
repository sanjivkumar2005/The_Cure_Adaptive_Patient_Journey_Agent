import { X } from 'lucide-react'
import { useNotifications } from '../../hooks/useNotifications'

interface NotificationPanelProps {
  isOpen: boolean
  onClose: () => void
}

function relativeTime(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime()
  const mins = Math.floor(diff / 60_000)
  if (mins < 1) return 'Just now'
  if (mins < 60) return `${mins} minute${mins !== 1 ? 's' : ''} ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs} hour${hrs !== 1 ? 's' : ''} ago`
  const days = Math.floor(hrs / 24)
  return `${days} day${days !== 1 ? 's' : ''} ago`
}

export function NotificationPanel({ isOpen, onClose }: NotificationPanelProps) {
  const { notifications, markRead, markAllRead } = useNotifications()

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/20"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed top-0 right-0 z-30 h-full w-80 bg-white border-l border-gray-200 flex flex-col
          transform transition-transform duration-200
          ${isOpen ? 'translate-x-0' : 'translate-x-full'}`}
      >
        <div className="flex items-center justify-between px-4 py-4 border-b border-gray-200">
          <h2 className="text-sm font-semibold text-gray-900">Notifications</h2>
          <div className="flex items-center gap-3">
            {notifications.some((n) => !n.is_read) && (
              <button
                onClick={markAllRead}
                className="text-xs text-sky-600 hover:underline"
              >
                Mark all read
              </button>
            )}
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto divide-y divide-gray-100">
          {notifications.length === 0 ? (
            <p className="p-6 text-sm text-gray-400 text-center">No notifications.</p>
          ) : (
            notifications.map((n) => (
              <button
                key={n.id}
                onClick={() => markRead(n.id)}
                className={`w-full text-left px-4 py-3 hover:bg-gray-50 transition-colors ${n.is_read ? 'opacity-50' : ''}`}
              >
                <p className="text-sm font-medium text-gray-900">{n.title}</p>
                <p className="text-xs text-gray-500 mt-0.5">{n.message}</p>
                <p className="text-xs text-gray-400 mt-1">{relativeTime(n.created_at)}</p>
              </button>
            ))
          )}
        </div>
      </aside>
    </>
  )
}
