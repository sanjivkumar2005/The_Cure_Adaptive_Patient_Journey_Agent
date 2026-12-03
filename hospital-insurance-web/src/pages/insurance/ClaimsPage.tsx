import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getClaims } from '../../api/insuranceApi'
import type { Claim } from '../../types'

const STATUS_OPTIONS = ['All', 'pending', 'under_review', 'approved', 'rejected', 'paid']

export function ClaimsPage() {
  const navigate = useNavigate()
  const [claims, setClaims] = useState<Claim[]>([])
  const [filter, setFilter] = useState('All')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    const params: Record<string, string> = filter !== 'All' ? { status: filter } : {}
    getClaims(params)
      .then(setClaims)
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [filter])

  const filtered = search
    ? claims.filter(
        (c) =>
          (c.patient_name ?? '').toLowerCase().includes(search.toLowerCase()) ||
          (c.policy_number ?? '').toLowerCase().includes(search.toLowerCase())
      )
    : claims

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row gap-3">
        {/* Status filter */}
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
              {s === 'All' ? 'All' : s.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
            </button>
          ))}
        </div>
        {/* Search */}
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search patient or policy…"
          className="sm:ml-auto px-3 py-1 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-400"
        />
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
                {['Patient', 'Policy', 'Amount Claimed', 'Submitted', 'Status', 'Actions'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-sm text-gray-400">No claims found.</td>
                </tr>
              ) : (
                filtered.map((c) => (
                  <tr key={c.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-3">{c.patient_name ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-500">{c.policy_number ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-700">
                      {c.amount_claimed != null ? `$${c.amount_claimed.toLocaleString()}` : '—'}
                    </td>
                    <td className="px-4 py-3 text-gray-500">{new Date(c.submitted_at).toLocaleDateString()}</td>
                    <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => navigate(`/insurance/claims/${c.id}`)}
                        className="text-xs px-2 py-1 rounded bg-sky-100 text-sky-700 hover:bg-sky-200"
                      >
                        View
                      </button>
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
