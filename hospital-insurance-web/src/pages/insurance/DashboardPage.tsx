import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import {
  FileText,
  Clock,
  CheckCircle2,
  XCircle,
  IndianRupee,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'
import { StatsCard } from '../../components/ui/StatsCard'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import {
  getDashboardStats,
  getClaimStatusDistribution,
  getMonthlyClaimsOverview,
  getClaims,
} from '../../api/insuranceApi'
import type {
  InsuranceDashboardStats,
  ClaimStatusDistribution,
  MonthlyClaimOverview,
  Claim,
} from '../../types'

const PIE_COLORS: Record<string, string> = {
  pending: '#F59E0B',
  approved: '#10B981',
  rejected: '#EF4444',
  under_review: '#6366F1',
  additional_info_required: '#F97316',
  paid: '#14B8A6',
}

export function DashboardPage() {
  const navigate = useNavigate()
  const [stats, setStats] = useState<InsuranceDashboardStats | null>(null)
  const [distribution, setDistribution] = useState<ClaimStatusDistribution[]>([])
  const [monthly, setMonthly] = useState<MonthlyClaimOverview[]>([])
  const [recent, setRecent] = useState<Claim[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setError(null)
      const [s, d, m, claims] = await Promise.all([
        getDashboardStats(),
        getClaimStatusDistribution(),
        getMonthlyClaimsOverview(),
        getClaims({ limit: '6', sort: 'desc' }),
      ])
      setStats(s)
      setDistribution(d)
      setMonthly(m)
      setRecent(claims.slice(0, 6))
    } catch {
      setError('Unable to load insurance dashboard metrics.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
    const timer = setInterval(load, 20_000)
    return () => clearInterval(timer)
  }, [load])

  if (loading) return <LoadingSpinner />
  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-2xl p-5 flex items-center justify-between">
        <p className="text-sm text-rose-700 font-medium">{error}</p>
        <button onClick={load} className="px-3 py-1.5 text-xs font-semibold bg-rose-600 text-white rounded-lg">
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">Claims adjudication, AI risk triage &amp; financial overview</p>
        <button
          onClick={load}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-600 bg-white border border-slate-200 rounded-xl hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {/* Primary KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard label="Total Claims" value={stats?.total_claims ?? 0} icon={FileText} accent="blue" />
        <StatsCard
          label="Pending Review"
          value={stats?.pending_review ?? 0}
          subtitle={`${stats?.additional_info_requested ?? 0} awaiting info`}
          icon={Clock}
          accent="amber"
        />
        <StatsCard
          label="Total Approved"
          value={stats?.approved_total ?? 0}
          subtitle={`${stats?.approved_this_month ?? 0} this month`}
          icon={CheckCircle2}
          accent="teal"
        />
        <StatsCard
          label="Total Rejected"
          value={stats?.rejected_total ?? 0}
          subtitle={`${stats?.rejected_this_month ?? 0} this month`}
          icon={XCircle}
          accent="rose"
        />
      </div>

      {/* Financial KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatsCard
          label="Total Requested Amount"
          value={`₹${(stats?.total_requested_amount ?? 0).toLocaleString()}`}
          icon={IndianRupee}
          accent="indigo"
        />
        <StatsCard
          label="Total Approved Amount"
          value={`₹${(stats?.total_approved_amount ?? 0).toLocaleString()}`}
          icon={CheckCircle2}
          accent="teal"
        />
        <StatsCard
          label="Info Requested"
          value={stats?.additional_info_requested ?? 0}
          icon={AlertCircle}
          accent="amber"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Monthly Claims: Requested vs Approved (₹)</h2>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={monthly} margin={{ top: 5, right: 10, bottom: 0, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="requested_amount" name="Requested (₹)" fill="#0284c7" radius={[5, 5, 0, 0]} />
              <Bar dataKey="approved_amount" name="Approved (₹)" fill="#0d9488" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Claim Status Distribution</h2>
          {distribution.length > 0 ? (
            <ResponsiveContainer width="100%" height={230}>
              <PieChart>
                <Pie
                  data={distribution}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={78}
                  paddingAngle={2}
                >
                  {distribution.map((entry) => (
                    <Cell key={entry.status} fill={PIE_COLORS[entry.status] ?? '#64748b'} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend iconType="circle" iconSize={8} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-slate-400 text-center py-12">No claim distribution data yet.</p>
          )}
        </div>
      </div>

      {/* Recent Claims */}
      <div className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-sm">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900">Recent Incoming Claims</h2>
          <button
            onClick={() => navigate('/insurance/claims')}
            className="text-xs font-semibold text-sky-600 hover:underline"
          >
            Review all claims
          </button>
        </div>
        {recent.length === 0 ? (
          <p className="p-6 text-sm text-slate-400">No claims submitted yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  {['Claim #', 'Patient', 'Hospital', 'Amount (₹)', 'AI Prediction', 'Status'].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recent.map((c) => (
                  <tr
                    key={c.id}
                    className="cursor-pointer hover:bg-slate-50 transition-colors"
                    onClick={() => navigate(`/insurance/claims/${c.id}`)}
                  >
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-sky-700">{c.claim_number ?? c.id.slice(0, 8)}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">{c.patient_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{c.hospital_name ?? '—'}</td>
                    <td className="px-4 py-3 font-semibold text-slate-800">₹{c.amount_claimed.toLocaleString()}</td>
                    <td className="px-4 py-3">
                      {c.predicted_status ? <StatusBadge status={c.predicted_status} /> : <span className="text-xs text-slate-400">Not run</span>}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
