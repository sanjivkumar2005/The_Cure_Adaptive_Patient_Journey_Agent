import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getAppointments, updateAppointmentStatus } from '../../api/hospitalApi'
import type { Appointment } from '../../types'

const STATUS_OPTIONS = ['All', 'Today', 'pending', 'confirmed', 'completed', 'rejected', 'cancelled']

export function AppointmentsPage() {
  const navigate = useNavigate()
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [filter, setFilter] = useState('All')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [rejectTarget, setRejectTarget] = useState<Appointment | null>(null)
  const [rejectReason, setRejectReason] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    const params: Record<string, string> =
      filter !== 'All' && filter !== 'Today' ? { status: filter } : {}
    getAppointments(params)
      .then(setAppointments)
      .catch(() => setError('Could not load appointments. Please try again.'))
      .finally(() => setLoading(false))
  }, [filter])

  useEffect(() => {
    load()
  }, [load])

  const handleStatusUpdate = async (
    id: string,
    status: string,
    e?: React.MouseEvent,
    reason?: string
  ) => {
    e?.stopPropagation()
    try {
      const updated = await updateAppointmentStatus(id, status, undefined, reason)
      setAppointments((prev) => prev.map((a) => (a.id === id ? updated : a)))
    } catch {
      // ignore
    }
  }

  const todayStr = new Date().toDateString()
  const visible =
    filter === 'Today'
      ? appointments.filter((a) => a.scheduled_at && new Date(a.scheduled_at).toDateString() === todayStr)
      : appointments

  return (
    <div className="space-y-4">
      <div className="flex gap-2 flex-wrap">
        {STATUS_OPTIONS.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3.5 py-1.5 text-xs font-semibold rounded-full border transition-colors ${
              filter === s
                ? 'border-sky-600 bg-sky-50 text-sky-700'
                : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
            }`}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : error ? (
        <p className="text-sm text-rose-600">{error}</p>
      ) : (
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  {['Patient', 'Doctor', 'Date / Time', 'Reason', 'Status', 'Actions'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visible.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-10 text-center text-sm text-slate-400">
                      No appointments found.
                    </td>
                  </tr>
                ) : (
                  visible.map((a) => (
                    <tr
                      key={a.id}
                      className="cursor-pointer hover:bg-slate-50 transition-colors"
                      onClick={() => navigate(`/hospital/appointments/${a.id}`)}
                    >
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-900">{a.patient_name ?? '—'}</p>
                        {a.patient_number && <p className="text-xs text-slate-400">{a.patient_number}</p>}
                      </td>
                      <td className="px-4 py-3">
                        <p className="text-slate-800">{a.doctor_name ?? '—'}</p>
                        {a.doctor_specialisation && <p className="text-xs text-slate-400">{a.doctor_specialisation}</p>}
                      </td>
                      <td className="px-4 py-3 text-slate-600 whitespace-nowrap">
                        {a.scheduled_at
                          ? new Date(a.scheduled_at).toLocaleString(undefined, {
                              month: 'short',
                              day: 'numeric',
                              hour: '2-digit',
                              minute: '2-digit',
                            })
                          : '—'}
                      </td>
                      <td className="px-4 py-3 text-slate-500 max-w-[200px] truncate">{a.reason ?? '—'}</td>
                      <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                      <td className="px-4 py-3">
                        <div className="flex gap-1.5 flex-wrap">
                          {a.status === 'pending' && (
                            <>
                              <button
                                onClick={(e) => handleStatusUpdate(a.id, 'confirmed', e)}
                                className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-emerald-100 text-emerald-700 hover:bg-emerald-200"
                              >
                                Accept
                              </button>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation()
                                  setRejectTarget(a)
                                  setRejectReason('')
                                }}
                                className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-rose-100 text-rose-700 hover:bg-rose-200"
                              >
                                Reject
                              </button>
                            </>
                          )}
                          {a.status === 'confirmed' && (
                            <button
                              onClick={(e) => handleStatusUpdate(a.id, 'completed', e)}
                              className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-sky-100 text-sky-700 hover:bg-sky-200"
                            >
                              Complete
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
        </div>
      )}

      {rejectTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-md space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Reject Appointment</h3>
            <p className="text-xs text-slate-500">
              Provide a reason for declining {rejectTarget.patient_name ?? 'this patient'}&apos;s request:
            </p>
            <textarea
              rows={3}
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="e.g. Doctor unavailable at requested hour"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
            />
            <div className="flex justify-end gap-2">
              <button onClick={() => setRejectTarget(null)} className="px-4 py-2 text-sm text-slate-600">
                Cancel
              </button>
              <button
                onClick={async () => {
                  await handleStatusUpdate(rejectTarget.id, 'rejected', undefined, rejectReason)
                  setRejectTarget(null)
                }}
                className="px-4 py-2 text-sm font-semibold bg-rose-600 hover:bg-rose-700 text-white rounded-xl"
              >
                Confirm Rejection
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
