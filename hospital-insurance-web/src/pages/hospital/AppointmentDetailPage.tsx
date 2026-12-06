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
  const [summary, setSummary] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    getAppointmentById(id)
      .then((a) => {
        setAppointment(a)
        setNotes(a.notes ?? '')
        setSummary(a.consultation_summary ?? '')
      })
      .catch(() => setError('Could not load appointment details.'))
      .finally(() => setLoading(false))
  }, [id])

  const handleStatusUpdate = async (status: string) => {
    if (!id) return
    setSaving(true)
    try {
      const updated = await updateAppointmentStatus(
        id,
        status,
        notes,
        status === 'rejected' ? notes : undefined,
        summary
      )
      setAppointment(updated)
    } catch {
      setError('Could not update appointment status.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (error || !appointment) return <p className="text-sm text-rose-600">{error ?? 'Appointment not found.'}</p>

  return (
    <div className="space-y-5 max-w-2xl">
      <button
        onClick={() => navigate('/hospital/appointments')}
        className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-800"
      >
        <ArrowLeft className="w-4 h-4" /> Back to appointments
      </button>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">Appointment Details</h2>
            <p className="text-xs text-slate-500 mt-0.5">ID: {appointment.id}</p>
          </div>
          <StatusBadge status={appointment.status} />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Detail label="Patient" value={appointment.patient_name ?? '—'} />
          <Detail label="Doctor" value={appointment.doctor_name ?? '—'} />
          <Detail
            label="Scheduled Time"
            value={appointment.scheduled_at ? new Date(appointment.scheduled_at).toLocaleString() : '—'}
          />
          <Detail label="Hospital" value={appointment.hospital_name ?? '—'} />
          <div className="col-span-2">
            <Detail label="Reason for Visit" value={appointment.reason ?? '—'} />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">Clinical Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={2}
            className="w-full text-sm px-3 py-2 border border-slate-300 rounded-xl"
            placeholder="Clinical notes or rejection reason…"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1">Consultation Summary</label>
          <textarea
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            rows={2}
            className="w-full text-sm px-3 py-2 border border-slate-300 rounded-xl"
            placeholder="Vitals, diagnosis, and follow-up plan…"
          />
        </div>

        <div className="flex gap-2.5 flex-wrap pt-2">
          {appointment.status === 'pending' && (
            <>
              <button
                disabled={saving}
                onClick={() => handleStatusUpdate('confirmed')}
                className="px-4 py-2 text-sm font-semibold bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl disabled:opacity-50"
              >
                Accept Appointment
              </button>
              <button
                disabled={saving}
                onClick={() => handleStatusUpdate('rejected')}
                className="px-4 py-2 text-sm font-semibold bg-rose-100 hover:bg-rose-200 text-rose-700 rounded-xl disabled:opacity-50"
              >
                Reject
              </button>
            </>
          )}
          {appointment.status === 'confirmed' && (
            <button
              disabled={saving}
              onClick={() => handleStatusUpdate('completed')}
              className="px-4 py-2 text-sm font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl disabled:opacity-50"
            >
              Mark Completed
            </button>
          )}
          {(appointment.status === 'completed' || appointment.status === 'confirmed') && (
            <button
              onClick={() =>
                navigate(
                  `/hospital/prescriptions/upload?appointmentId=${appointment.id}&patientId=${appointment.patient_id}`
                )
              }
              className="px-4 py-2 text-sm font-semibold bg-teal-600 hover:bg-teal-700 text-white rounded-xl"
            >
              Issue Prescription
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
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-sm font-semibold text-slate-800">{value}</p>
    </div>
  )
}
