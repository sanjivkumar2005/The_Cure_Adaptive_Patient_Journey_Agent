import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { StatsCard } from '../../components/ui/StatsCard'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { getDashboardStats, getClaimStatusDistribution, getClaims } from '../../api/insuranceApi'
import type { InsuranceDashboardStats, ClaimStatusDistribution, Claim } from '../../types'

const PIE_COLORS: Record<string, string> = {
  pending: '#EAB308',
  approved: '#0EA5E9',
  rejected: '#EF4444',
  under_review: '#9CA3AF',
  paid: '#14B8A6',
}

export function DashboardPage() {
  const navigate = useNavigate()
  const [stats, setStats] = useState<InsuranceDashboardStats | null>(null)
  const [distribution, setDistribution] = useState<ClaimStatusDistribution[]>([])
  const [recent, setRecent] = useState<Claim[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const [s, d, claims] = await Promise.all([
          getDashboardStats(),
          getClaimStatusDistribution(),
          getClaims({ limit: '5', sort: 'desc' }),
        ])
        setStats(s)
        setDistribution(d)
        setRecent(claims.slice(0, 5))
      } catch {
        setError('Could not load data. Please try again.')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-red-600">{error}</p>

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard label="Total Claims" value={stats?.total_claims ?? 0} />
        <StatsCard label="Pending Review" value={stats?.pending_review ?? 0} />
        <StatsCard label="Approved This Month" value={stats?.approved_this_month ?? 0} />
        <StatsCard label="Rejected This Month" value={stats?.rejected_this_month ?? 0} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pie chart */}
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-900 mb-4">Claim status distribution</h2>
          {distribution.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={distribution}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  outerRadius={70}
                >
                  {distribution.map((entry) => (
                    <Cell key={entry.status} fill={PIE_COLORS[entry.status] ?? '#6B7280'} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend iconType="circle" iconSize={8} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-gray-400 text-center py-8">No data available.</p>
          )}
        </div>

        {/* Recent claims */}
        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <div className="px-5 py-4 border-b border-gray-100">
            <h2 className="text-sm font-semibold text-gray-900">Recent Claims</h2>
          </div>
          {recent.length === 0 ? (
            <p className="p-5 text-sm text-gray-400">No claims yet.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Patient', 'Amount', 'Date', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {recent.map((c) => (
                  <tr
                    key={c.id}
                    className="cursor-pointer hover:bg-gray-50"
                    onClick={() => navigate(`/insurance/claims/${c.id}`)}
                  >
                    <td className="px-4 py-3">{c.patient_name ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-700">
                      {c.amount_claimed != null ? `$${c.amount_claimed.toLocaleString()}` : '—'}
                    </td>
                    <td className="px-4 py-3 text-gray-500">{new Date(c.submitted_at).toLocaleDateString()}</td>
                    <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
