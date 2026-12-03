import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts'
import { StatsCard } from '../../components/ui/StatsCard'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import {
  getDashboardStats,
  getWeeklyAppointments,
  getAppointments,
} from '../../api/hospitalApi'
import type { DashboardStats, WeeklyAppointmentData, Appointment } from '../../types'

export function DashboardPage() {
  const navigate = useNavigate()
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [weekly, setWeekly] = useState<WeeklyAppointmentData[]>([])
  const [recent, setRecent] = useState<Appointment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const [s, w, appts] = await Promise.all([
          getDashboardStats(),
          getWeeklyAppointments(),
          getAppointments({ limit: '5', sort: 'desc' }),
        ])
        setStats(s)
        setWeekly(w)
        setRecent(appts.slice(0, 5))
      } catch {
        setError('Could not load data. Please try again.')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-red-600">{error}</p>

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard label="Today's Appointments" value={stats?.today_appointments ?? 0} />
        <StatsCard label="Active Patients" value={stats?.active_patients ?? 0} />
        <StatsCard label="Pending Prescriptions" value={stats?.pending_prescriptions ?? 0} />
        <StatsCard label="Doctors Available" value={stats?.doctors_available ?? 0} />
      </div>

      {/* Weekly chart */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-900 mb-4">Appointments this week</h2>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={weekly} margin={{ top: 0, right: 0, bottom: 0, left: -20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey="day" tick={{ fontSize: 12 }} />
            <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
            <Tooltip />
            <Bar dataKey="count" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Recent appointments */}
      <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100">
          <h2 className="text-sm font-semibold text-gray-900">Recent Appointments</h2>
        </div>
        {recent.length === 0 ? (
          <p className="p-5 text-sm text-gray-400">No appointments yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                {['Patient', 'Doctor', 'Time', 'Status'].map((h) => (
                  <th
                    key={h}
                    className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recent.map((a) => (
                <tr
                  key={a.id}
                  className="cursor-pointer hover:bg-gray-50 transition-colors"
                  onClick={() => navigate(`/hospital/appointments/${a.id}`)}
                >
                  <td className="px-4 py-3 text-gray-700">{a.patient_name ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-700">{a.doctor_name ?? '—'}</td>
                  <td className="px-4 py-3 text-gray-500">
                    {new Date(a.scheduled_at).toLocaleString(undefined, {
                      month: 'short',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={a.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
