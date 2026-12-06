import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { getPatients } from '../../api/hospitalApi'
import type { PatientProfile } from '../../types'

function calcAge(dob?: string): string {
  if (!dob) return '—'
  const d = new Date(dob)
  if (Number.isNaN(d.getTime())) return '—'
  const diff = Date.now() - d.getTime()
  const age = Math.floor(diff / (365.25 * 24 * 60 * 60 * 1000))
  return `${age} yrs`
}

export function PatientsPage() {
  const navigate = useNavigate()
  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getPatients()
      .then(setPatients)
      .catch(() => setError('Could not load patients. Please try again.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-rose-600">{error}</p>

  const filtered = search.trim()
    ? patients.filter(
        (p) =>
          (p.full_name ?? '').toLowerCase().includes(search.toLowerCase()) ||
          (p.patient_number ?? '').toLowerCase().includes(search.toLowerCase()) ||
          (p.phone ?? '').toLowerCase().includes(search.toLowerCase())
      )
    : patients

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative max-w-sm w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Patient ID, name, or phone…"
            className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30"
          />
        </div>
        <span className="text-xs font-medium text-slate-500">{filtered.length} patient(s)</span>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Patient ID', 'Full Name', 'Age / Gender', 'Blood Type', 'Contact', 'Registered'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-slate-400">
                    No patients found for this hospital.
                  </td>
                </tr>
              ) : (
                filtered.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => navigate(`/hospital/patients/${p.user_id}`)}
                    className="cursor-pointer hover:bg-slate-50 transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-sky-700">
                      {p.patient_number ?? p.user_id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3 font-semibold text-slate-900">{p.full_name}</td>
                    <td className="px-4 py-3 text-slate-600">
                      {calcAge(p.date_of_birth)} {p.gender ? `• ${p.gender}` : ''}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{p.blood_type ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{p.phone ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-500">
                      {p.created_at ? new Date(p.created_at).toLocaleDateString() : '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
