import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getPolicies } from '../../api/insuranceApi'
import type { Policy } from '../../types'

export function PoliciesPage() {
  const [policies, setPolicies] = useState<Policy[]>([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getPolicies()
      .then(setPolicies)
      .catch(() => setError('Could not load insurance policies.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-rose-600">{error}</p>

  const filtered = search.trim()
    ? policies.filter(
        (p) =>
          (p.patient_name ?? '').toLowerCase().includes(search.toLowerCase()) ||
          (p.patient_number ?? '').toLowerCase().includes(search.toLowerCase()) ||
          p.policy_number.toLowerCase().includes(search.toLowerCase()) ||
          (p.coverage_type ?? '').toLowerCase().includes(search.toLowerCase())
      )
    : policies

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative max-w-sm w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search member name, PAT ID, or policy #…"
            className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30"
          />
        </div>
        <span className="text-xs font-medium text-slate-500">{filtered.length} policy record(s)</span>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Member', 'Policy #', 'Plan Type', 'Coverage (₹)', 'Valid From', 'Valid Until', 'Status'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">No policies found.</td>
                </tr>
              ) : (
                filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900">{p.patient_name ?? '—'}</p>
                      {p.patient_number && <p className="text-xs text-slate-400">{p.patient_number}</p>}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-sky-700 font-semibold">{p.policy_number}</td>
                    <td className="px-4 py-3 text-slate-700">{p.coverage_type ?? '—'}</td>
                    <td className="px-4 py-3 font-semibold text-slate-800">
                      {p.coverage_amount != null ? `₹${p.coverage_amount.toLocaleString()}` : '—'}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {p.valid_from ? new Date(p.valid_from).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {p.valid_until ? new Date(p.valid_until).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={p.is_active ? 'active' : 'inactive'} /></td>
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
