import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import {
  getPatientFullProfile,
  getPatientAppointments,
  getPatientPrescriptions,
} from '../../api/hospitalApi'
import type { PatientProfile, Appointment, Prescription, Policy } from '../../types'

type Tab = 'overview' | 'appointments' | 'prescriptions' | 'insurance'

export function PatientDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [patient, setPatient] = useState<PatientProfile | null>(null)
  const [policies, setPolicies] = useState<Policy[]>([])
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([])
  const [activeTab, setActiveTab] = useState<Tab>('overview')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    Promise.all([
      getPatientFullProfile(id),
      getPatientAppointments(id),
      getPatientPrescriptions(id),
    ])
      .then(([full, appts, rxs]) => {
        setPatient(full.profile)
        setPolicies(full.active_insurance ?? [])
        setAppointments(appts)
        setPrescriptions(rxs)
      })
      .catch(() => setError('Could not load authorized patient details.'))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <LoadingSpinner />
  if (error || !patient) return <p className="text-sm text-rose-600">{error ?? 'Patient not found.'}</p>

  const tabs: { key: Tab; label: string }[] = [
    { key: 'overview', label: 'Overview & History' },
    { key: 'appointments', label: `Appointments (${appointments.length})` },
    { key: 'prescriptions', label: `Prescriptions (${prescriptions.length})` },
    { key: 'insurance', label: `Insurance (${policies.length})` },
  ]

  return (
    <div className="space-y-5">
      <button
        onClick={() => navigate('/hospital/patients')}
        className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-800"
      >
        <ArrowLeft className="w-4 h-4" /> Back to patients
      </button>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <span className="text-xs font-mono font-semibold text-sky-700 bg-sky-50 px-2.5 py-0.5 rounded-full">
              {patient.patient_number ?? patient.user_id.slice(0, 8)}
            </span>
            <h2 className="text-lg font-bold text-slate-900 mt-1">{patient.full_name}</h2>
          </div>
          <button
            onClick={() => navigate(`/hospital/prescriptions/upload?patientId=${patient.user_id}`)}
            className="px-3.5 py-2 text-xs font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl"
          >
            + Add Prescription
          </button>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-4 pt-4 border-t border-slate-100">
          <Detail label="Date of Birth" value={patient.date_of_birth ? new Date(patient.date_of_birth).toLocaleDateString() : '—'} />
          <Detail label="Blood Type" value={patient.blood_type ?? '—'} />
          <Detail label="Phone" value={patient.phone ?? '—'} />
          <Detail label="Gender" value={patient.gender ?? '—'} />
        </div>
      </div>

      <div className="flex border-b border-slate-200 gap-2 overflow-x-auto">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setActiveTab(t.key)}
            className={`px-4 py-2.5 text-sm font-semibold whitespace-nowrap border-b-2 -mb-px transition-colors ${
              activeTab === t.key
                ? 'border-sky-600 text-sky-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Medical History</p>
            <p className="text-sm text-slate-700 mt-1">{patient.medical_history || 'No chronic history recorded.'}</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Allergies</p>
            <div className="flex flex-wrap gap-2 mt-1">
              {patient.allergies && patient.allergies.length > 0 ? (
                patient.allergies.map((a) => (
                  <span key={a} className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 text-xs font-medium">
                    {a}
                  </span>
                ))
              ) : (
                <span className="text-sm text-slate-500">None reported</span>
              )}
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100">
            <Detail label="Address" value={patient.address ?? '—'} />
            <Detail
              label="Emergency Contact"
              value={
                patient.emergency_contact_name
                  ? `${patient.emergency_contact_name} (${patient.emergency_contact_phone ?? '—'})`
                  : '—'
              }
            />
          </div>
        </div>
      )}

      {activeTab === 'appointments' && (
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">
          {appointments.length === 0 ? (
            <p className="p-6 text-sm text-slate-400">No appointments found.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  {['Doctor', 'Date/Time', 'Reason', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {appointments.map((a) => (
                  <tr
                    key={a.id}
                    className="cursor-pointer hover:bg-slate-50"
                    onClick={() => navigate(`/hospital/appointments/${a.id}`)}
                  >
                    <td className="px-4 py-3 font-medium">{a.doctor_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-500">{new Date(a.scheduled_at).toLocaleString()}</td>
                    <td className="px-4 py-3 text-slate-600">{a.reason ?? '—'}</td>
                    <td className="px-4 py-3"><StatusBadge status={a.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === 'prescriptions' && (
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">
          {prescriptions.length === 0 ? (
            <p className="p-6 text-sm text-slate-400">No prescriptions recorded.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {prescriptions.map((p) => (
                <div key={p.id} className="p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{p.doctor_name ?? 'Hospital Prescription'}</p>
                      <p className="text-xs text-slate-500">
                        {p.diagnosis || 'General Consultation'} • {new Date(p.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <StatusBadge status={p.is_verified ? 'verified' : 'pending_verification'} />
                  </div>
                  {p.medicines?.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {p.medicines.map((m, idx) => (
                        <span key={idx} className="px-2.5 py-1 bg-slate-100 rounded-lg text-xs text-slate-700">
                          {m.medicine_name} {m.dosage} · {m.frequency}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'insurance' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-5">
          {policies.length === 0 ? (
            <p className="text-sm text-slate-400">No active insurance policies on file.</p>
          ) : (
            <div className="space-y-3">
              {policies.map((pol) => (
                <div key={pol.id} className="p-4 border border-slate-200 rounded-xl flex items-center justify-between">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{pol.policy_number}</p>
                    <p className="text-xs text-slate-500">
                      {pol.company_name} • {pol.coverage_type} • Coverage ₹{pol.coverage_amount?.toLocaleString() ?? '—'}
                    </p>
                  </div>
                  <StatusBadge status={pol.is_active ? 'active' : 'inactive'} />
                </div>
              ))}
            </div>
          )}
        </div>
      )}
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
