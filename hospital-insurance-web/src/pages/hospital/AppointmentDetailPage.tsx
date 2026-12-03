import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getAppointmentById, updateAppointmentStatus } from '../../api/hospitalApi'
import type { Appointment } from '../../types'

export function AppointmentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [appointment, setAppointment] = useState<Appointment | null>(null)
  const [notes, setNotes] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    getAppointmentById(id)
      .then((a) => {
        setAppointment(a)
        setNotes(a.notes ?? '')
      })
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [id])

  const handleStatusUpdate = async (status: string) => {
    if (!id) return
    setSaving(true)
    try {
      const updated = await updateAppointmentStatus(id, status, notes)
      setAppointment(updated)
    } catch {
      setError('Could not update status. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (error || !appointment) return <p className="text-sm text-red-600">{error ?? 'Appointment not found.'}</p>

  return (
    <div className="space-y-5 max-w-2xl">
      <button
        onClick={() => navigate('/hospital/appointments')}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
      >
        <ArrowLeft className="w-4 h-4" /> Back to appointments
      </button>

      <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
        <div className="flex items-start justify-between">
          <h2 className="text-base font-semibold text-gray-900">Appointment Details</h2>
          <StatusBadge status={appointment.status} />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Detail label="Patient" value={appointment.patient_name ?? '—'} />
          <Detail label="Doctor" value={appointment.doctor_name ?? '—'} />
          <Detail label="Date / Time" value={new Date(appointment.scheduled_at).toLocaleString(undefined, { weekday: 'short', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })} />
          <Detail label="Hospital" value={appointment.hospital_name ?? '—'} />
          <Detail label="Reason" value={appointment.reason ?? '—'} />
        </div>

        {/* Notes */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
            disabled={appointment.status === 'completed' || appointment.status === 'cancelled'}
            className="w-full text-sm px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-400 disabled:bg-gray-50 disabled:text-gray-500 resize-none"
            placeholder="Clinical notes…"
          />
        </div>

        {/* Actions */}
        <div className="flex gap-3 flex-wrap">
          {appointment.status === 'pending' && (
            <button
              disabled={saving}
              onClick={() => handleStatusUpdate('confirmed')}
              className="px-4 py-2 text-sm font-medium bg-green-600 hover:bg-green-700 text-white rounded-lg disabled:opacity-50"
            >
              Confirm
            </button>
          )}
          {(appointment.status === 'pending' || appointment.status === 'confirmed') && (
            <button
              disabled={saving}
              onClick={() => handleStatusUpdate('cancelled')}
              className="px-4 py-2 text-sm font-medium bg-red-100 hover:bg-red-200 text-red-700 rounded-lg disabled:opacity-50"
            >
              Cancel
            </button>
          )}
          {appointment.status === 'confirmed' && (
            <button
              disabled={saving}
              onClick={() => handleStatusUpdate('completed')}
              className="px-4 py-2 text-sm font-medium bg-sky-500 hover:bg-sky-600 text-white rounded-lg disabled:opacity-50"
            >
              Mark Completed
            </button>
          )}
          {appointment.status === 'completed' && (
            <button
              onClick={() => navigate(`/hospital/prescriptions/upload?appointmentId=${appointment.id}&patientId=${appointment.patient_id}`)}
              className="px-4 py-2 text-sm font-medium bg-teal-600 hover:bg-teal-700 text-white rounded-lg"
            >
              Upload Prescription
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-sm font-medium text-gray-800">{value}</p>
    </div>
  )
}
