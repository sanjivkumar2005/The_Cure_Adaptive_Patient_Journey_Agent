import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from 'recharts'
import {
  Users,
  UserCheck,
  CalendarClock,
  CheckCircle2,
  Clock,
  FilePlus2,
  RefreshCw,
} from 'lucide-react'
import { StatsCard } from '../../components/ui/StatsCard'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import {
  getDashboardStats,
  getWeeklyAppointments,
  getMonthlyTrends,
  getAppointments,
} from '../../api/hospitalApi'
import type { DashboardStats, WeeklyAppointmentData, MonthlyTrendData, Appointment } from '../../types'

export function DashboardPage() {
  const navigate = useNavigate()
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [weekly, setWeekly] = useState<WeeklyAppointmentData[]>([])
  const [monthly, setMonthly] = useState<MonthlyTrendData[]>([])
  const [recent, setRecent] = useState<Appointment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setError(null)
      const [s, w, m, appts] = await Promise.all([
        getDashboardStats(),
        getWeeklyAppointments(),
        getMonthlyTrends(),
        getAppointments({ limit: '6', sort: 'desc' }),
      ])
      setStats(s)
      setWeekly(w)
      setMonthly(m)
      setRecent(appts.slice(0, 6))
    } catch {
      setError('Unable to load hospital dashboard metrics. Please verify backend connectivity.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
    const timer = setInterval(load, 20_000)
    return () => clearInterval(timer)
  }, [load])

  if (loading) return <LoadingSpinner />
  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-2xl p-5 flex items-center justify-between">
        <p className="text-sm text-rose-700 font-medium">{error}</p>
        <button onClick={load} className="px-3 py-1.5 text-xs font-semibold bg-rose-600 text-white rounded-lg">
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">Real-time clinical operations &amp; patient flow overview</p>
        <button
          onClick={load}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-600 bg-white border border-slate-200 rounded-xl hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {/* Primary KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard
          label="Total Hospital Patients"
          value={stats?.total_patients ?? 0}
          subtitle={`${stats?.active_patients ?? 0} with appointments`}
          icon={Users}
          accent="blue"
        />
        <StatsCard
          label="Active Doctors"
          value={`${stats?.active_doctors ?? 0} / ${stats?.total_doctors ?? 0}`}
          subtitle={`${stats?.doctors_available ?? 0} available for booking`}
          icon={UserCheck}
          accent="teal"
        />
        <StatsCard
          label="Today's Appointments"
          value={stats?.today_appointments ?? 0}
          subtitle={`${stats?.pending_appointments ?? 0} pending approval`}
          icon={CalendarClock}
          accent="amber"
        />
        <StatsCard
          label="Insurance Claims"
          value={stats?.total_insurance_claims ?? 0}
          subtitle={`${stats?.pending_insurance_claims ?? 0} pending review`}
          icon={FilePlus2}
          accent="indigo"
        />
      </div>

      {/* Secondary KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatsCard
          label="Pending Appointments"
          value={stats?.pending_appointments ?? 0}
          icon={Clock}
          accent="amber"
        />
        <StatsCard
          label="Completed Consultations"
          value={stats?.completed_appointments ?? 0}
          icon={CheckCircle2}
          accent="teal"
        />
        <StatsCard
          label="Unverified Prescriptions"
          value={stats?.pending_prescriptions ?? 0}
          icon={FilePlus2}
          accent="rose"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Weekly Appointments</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={weekly} margin={{ top: 5, right: 10, bottom: 0, left: -20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748b' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748b' }} />
              <Tooltip />
              <Bar dataKey="count" name="Appointments" fill="#0284c7" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Monthly Appointment &amp; Patient Trends</h2>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={monthly} margin={{ top: 5, right: 10, bottom: 0, left: -20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748b' }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="appointments" name="Appointments" stroke="#0284c7" strokeWidth={2.5} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="patients" name="Unique Patients" stroke="#0d9488" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent appointments */}
      <div className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900">Recent Appointments</h2>
          <button
            onClick={() => navigate('/hospital/appointments')}
            className="text-xs font-semibold text-sky-600 hover:underline"
          >
            View all appointments
          </button>
        </div>
        {recent.length === 0 ? (
          <p className="p-6 text-sm text-slate-400">No appointments scheduled yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  {['Patient', 'Doctor', 'Date & Time', 'Reason', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recent.map((a) => (
                  <tr
                    key={a.id}
                    className="cursor-pointer hover:bg-slate-50 transition-colors"
                    onClick={() => navigate(`/hospital/appointments/${a.id}`)}
                  >
                    <td className="px-4 py-3 font-medium text-slate-800">{a.patient_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{a.doctor_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {a.scheduled_at
                        ? new Date(a.scheduled_at).toLocaleString(undefined, {
                            month: 'short',
                            day: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit',
                          })
                        : '—'}
                    </td>
                    <td className="px-4 py-3 text-slate-500 max-w-xs truncate">{a.reason ?? '—'}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
