import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getPatientById, getPatientAppointments, getPatientPrescriptions } from '../../api/hospitalApi'
import type { PatientProfile, Appointment, Prescription } from '../../types'

type Tab = 'overview' | 'appointments' | 'prescriptions'

export function PatientDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [patient, setPatient] = useState<PatientProfile | null>(null)
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([])
  const [activeTab, setActiveTab] = useState<Tab>('overview')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    getPatientById(id)
      .then(setPatient)
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [id])

  const loadAppointments = () => {
    if (!id || appointments.length) return
    getPatientAppointments(id).then(setAppointments).catch(() => {})
  }

  const loadPrescriptions = () => {
    if (!id || prescriptions.length) return
    getPatientPrescriptions(id).then(setPrescriptions).catch(() => {})
  }

  const handleTabChange = (tab: Tab) => {
    setActiveTab(tab)
    if (tab === 'appointments') loadAppointments()
    if (tab === 'prescriptions') loadPrescriptions()
  }

  if (loading) return <LoadingSpinner />
  if (error || !patient) return <p className="text-sm text-red-600">{error ?? 'Patient not found.'}</p>

  const tabs: { key: Tab; label: string }[] = [
    { key: 'overview', label: 'Overview' },
    { key: 'appointments', label: 'Appointments' },
    { key: 'prescriptions', label: 'Prescriptions' },
  ]

  return (
    <div className="space-y-5">
      <button
        onClick={() => navigate('/hospital/patients')}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
      >
        <ArrowLeft className="w-4 h-4" /> Back to patients
      </button>

      {/* Patient card */}
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-base font-semibold text-gray-900 mb-1">{patient.full_name}</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-3">
          <Detail label="Date of birth" value={patient.date_of_birth ? new Date(patient.date_of_birth).toLocaleDateString() : '—'} />
          <Detail label="Blood type" value={patient.blood_type ?? '—'} />
          <Detail label="Phone" value={patient.phone ?? '—'} />
          <Detail label="Gender" value={patient.gender ?? '—'} />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-gray-200 gap-1">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => handleTabChange(t.key)}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              activeTab === t.key
                ? 'border-sky-500 text-sky-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === 'overview' && (
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <p className="text-sm text-gray-600">
            {patient.address ? <span><strong>Address:</strong> {patient.address}</span> : 'No additional information available.'}
          </p>
          {patient.emergency_contact_name && (
            <p className="text-sm text-gray-600 mt-2">
              <strong>Emergency contact:</strong> {patient.emergency_contact_name}
              {patient.emergency_contact_phone ? ` — ${patient.emergency_contact_phone}` : ''}
            </p>
          )}
        </div>
      )}

      {activeTab === 'appointments' && (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          {appointments.length === 0 ? (
            <p className="p-5 text-sm text-gray-400">No appointments found.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Doctor', 'Date/Time', 'Reason', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {appointments.map((a) => (
                  <tr key={a.id} className="cursor-pointer hover:bg-gray-50" onClick={() => navigate(`/hospital/appointments/${a.id}`)}>
                    <td className="px-4 py-3">{a.doctor_name ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-500">{new Date(a.scheduled_at).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</td>
                    <td className="px-4 py-3 text-gray-500">{a.reason ?? '—'}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === 'prescriptions' && (
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          {prescriptions.length === 0 ? (
            <p className="p-5 text-sm text-gray-400">No prescriptions found.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Doctor', 'Date', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {prescriptions.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-3">{p.doctor_name ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-500">{new Date(p.created_at).toLocaleDateString()}</td>
                    <td className="px-4 py-3"><StatusBadge status={p.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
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
