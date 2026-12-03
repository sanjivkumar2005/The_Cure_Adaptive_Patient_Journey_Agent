import { useState, useEffect, useCallback } from 'react'
import type { Notification } from '../types'
import { getNotifications, markNotificationRead, markAllNotificationsRead } from '../api/notificationsApi'
import useAuthStore from '../store/authStore'

export function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([])
  const { isAuthenticated } = useAuthStore()

  const fetchNotifications = useCallback(async () => {
    if (!isAuthenticated) return
    try {
      const data = await getNotifications()
      setNotifications(data)
    } catch {
      // silently fail — notifications are non-critical
    }
  }, [isAuthenticated])

  useEffect(() => {
    fetchNotifications()
    const interval = setInterval(fetchNotifications, 30_000)
    return () => clearInterval(interval)
  }, [fetchNotifications])

  const markRead = async (id: string) => {
    try {
      await markNotificationRead(id)
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      )
    } catch {
      // ignore
    }
  }

  const markAllRead = async () => {
    try {
      await markAllNotificationsRead()
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })))
    } catch {
      // ignore
    }
  }

  const unreadCount = notifications.filter((n) => !n.is_read).length

  return { notifications, unreadCount, markRead, markAllRead, refetch: fetchNotifications }
}
