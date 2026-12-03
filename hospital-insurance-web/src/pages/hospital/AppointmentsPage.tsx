import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getAppointments, updateAppointmentStatus } from '../../api/hospitalApi'
import type { Appointment } from '../../types'

const STATUS_OPTIONS = ['All', 'pending', 'confirmed', 'completed', 'cancelled']

export function AppointmentsPage() {
  const navigate = useNavigate()
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [filter, setFilter] = useState('All')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    const params: Record<string, string> = filter !== 'All' ? { status: filter } : {}
    getAppointments(params)
      .then(setAppointments)
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [filter])

  const handleStatusUpdate = async (id: string, status: string, e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      const updated = await updateAppointmentStatus(id, status)
      setAppointments((prev) => prev.map((a) => (a.id === id ? updated : a)))
    } catch {
      // ignore
    }
  }

  return (
    <div className="space-y-4">
      {/* Filter */}
      <div className="flex gap-2 flex-wrap">
        {STATUS_OPTIONS.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1 text-sm rounded-full border transition-colors ${
              filter === s
                ? 'border-sky-500 bg-sky-50 text-sky-700 font-medium'
                : 'border-gray-200 text-gray-600 hover:border-gray-300'
            }`}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : error ? (
        <p className="text-sm text-red-600">{error}</p>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                {['Patient', 'Doctor', 'Date / Time', 'Reason', 'Status', 'Actions'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {appointments.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-sm text-gray-400">No appointments found.</td>
                </tr>
              ) : (
                appointments.map((a) => (
                  <tr
                    key={a.id}
                    className="cursor-pointer hover:bg-gray-50 transition-colors"
                    onClick={() => navigate(`/hospital/appointments/${a.id}`)}
                  >
                    <td className="px-4 py-3">{a.patient_name ?? '—'}</td>
                    <td className="px-4 py-3">{a.doctor_name ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-500 whitespace-nowrap">
                      {new Date(a.scheduled_at).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                    </td>
                    <td className="px-4 py-3 text-gray-500 max-w-[160px] truncate">{a.reason ?? '—'}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        {a.status === 'pending' && (
                          <button
                            onClick={(e) => handleStatusUpdate(a.id, 'confirmed', e)}
                            className="text-xs px-2 py-1 rounded bg-green-100 text-green-700 hover:bg-green-200"
                          >
                            Confirm
                          </button>
                        )}
                        {(a.status === 'pending' || a.status === 'confirmed') && (
                          <button
                            onClick={(e) => handleStatusUpdate(a.id, 'cancelled', e)}
                            className="text-xs px-2 py-1 rounded bg-red-100 text-red-700 hover:bg-red-200"
                          >
                            Cancel
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
