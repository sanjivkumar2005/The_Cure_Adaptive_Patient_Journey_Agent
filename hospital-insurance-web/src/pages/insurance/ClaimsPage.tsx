import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, ChevronLeft, ChevronRight } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getClaims } from '../../api/insuranceApi'
import type { Claim } from '../../types'

const STATUS_OPTIONS = ['All', 'pending', 'under_review', 'additional_info_required', 'approved', 'rejected', 'paid']
const PAGE_SIZE = 10

export function ClaimsPage() {
  const navigate = useNavigate()
  const [claims, setClaims] = useState<Claim[]>([])
  const [filter, setFilter] = useState('All')
  const [search, setSearch] = useState('')
  const [sortBy, setSortBy] = useState<'date_desc' | 'date_asc' | 'amount_desc'>('date_desc')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    setPage(1)
    const params: Record<string, string> = filter !== 'All' ? { status: filter } : {}
    getClaims(params)
      .then(setClaims)
      .catch(() => setError('Could not load insurance claims.'))
      .finally(() => setLoading(false))
  }, [filter])

  const filtered = claims
    .filter((c) => {
      if (!search.trim()) return true
      const q = search.toLowerCase()
      return (
        (c.claim_number ?? '').toLowerCase().includes(q) ||
        (c.patient_name ?? '').toLowerCase().includes(q) ||
        (c.patient_number ?? '').toLowerCase().includes(q) ||
        (c.hospital_name ?? '').toLowerCase().includes(q) ||
        (c.policy_number ?? '').toLowerCase().includes(q)
      )
    })
    .sort((a, b) => {
      if (sortBy === 'amount_desc') return b.amount_claimed - a.amount_claimed
      const da = new Date(a.submitted_at).getTime()
      const db = new Date(b.submitted_at).getTime()
      return sortBy === 'date_asc' ? da - db : db - da
    })

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  return (
    <div className="space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-center gap-3">
        <div className="flex gap-1.5 flex-wrap">
          {STATUS_OPTIONS.map((s) => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={`px-3 py-1.5 text-xs font-semibold rounded-full border transition-colors ${
                filter === s
                  ? 'border-sky-600 bg-sky-50 text-sky-700'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
              }`}
            >
              {s === 'All' ? 'All' : s.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 lg:ml-auto">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              placeholder="Claim #, Patient, Hospital, Policy…"
              className="pl-9 pr-3 py-1.5 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30"
            />
          </div>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'date_desc' | 'date_asc' | 'amount_desc')}
            className="px-3 py-1.5 text-xs font-medium bg-white border border-slate-200 rounded-xl"
          >
            <option value="date_desc">Newest First</option>
            <option value="date_asc">Oldest First</option>
            <option value="amount_desc">Highest Amount</option>
          </select>
        </div>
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
                  {['Claim ID', 'Patient', 'Hospital', 'Policy', 'Amount (₹)', 'Submitted', 'AI Risk', 'Status', 'Action'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {paged.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="px-4 py-10 text-center text-sm text-slate-400">
                      No claims match your criteria.
                    </td>
                  </tr>
                ) : (
                  paged.map((c) => (
                    <tr
                      key={c.id}
                      onClick={() => navigate(`/insurance/claims/${c.id}`)}
                      className="cursor-pointer hover:bg-slate-50 transition-colors"
                    >
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-sky-700">
                        {c.claim_number ?? c.id.slice(0, 8)}
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-900">{c.patient_name ?? '—'}</p>
                        {c.patient_number && <p className="text-xs text-slate-400">{c.patient_number}</p>}
                      </td>
                      <td className="px-4 py-3 text-slate-600">{c.hospital_name ?? '—'}</td>
                      <td className="px-4 py-3 text-slate-500 font-mono text-xs">{c.policy_number ?? '—'}</td>
                      <td className="px-4 py-3 font-semibold text-slate-800">₹{c.amount_claimed.toLocaleString()}</td>
                      <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                        {new Date(c.submitted_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3">
                        {c.latest_prediction ? (
                          <StatusBadge status={c.latest_prediction.risk_level} />
                        ) : c.predicted_status ? (
                          <StatusBadge status={c.predicted_status} />
                        ) : (
                          <span className="text-xs text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                      <td className="px-4 py-3">
                        <button
                          onClick={(e) => {
                            e.stopPropagation()
                            navigate(`/insurance/claims/${c.id}`)
                          }}
                          className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
              <span>
                Page {page} of {totalPages} ({filtered.length} claims)
              </span>
              <div className="flex gap-1">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                  className="p-1.5 rounded-lg border border-slate-200 disabled:opacity-40"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="p-1.5 rounded-lg border border-slate-200 disabled:opacity-40"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
