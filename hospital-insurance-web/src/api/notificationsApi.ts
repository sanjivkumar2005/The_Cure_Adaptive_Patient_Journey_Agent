import axiosClient from './axiosClient'
import type { Notification } from '../types'

export async function getNotifications(): Promise<Notification[]> {
  const res = await axiosClient.get<Notification[]>('/api/notifications')
  return res.data
}

export async function markNotificationRead(id: string): Promise<void> {
  await axiosClient.put(`/api/notifications/${id}/read`)
}

export async function markAllNotificationsRead(): Promise<void> {
  await axiosClient.put('/api/notifications/read-all')
}
