import { useEffect, useState, useCallback } from 'react'
import { Plus, Upload, Sparkles } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import {
  getHospitalClaims,
  createHospitalClaim,
  getPatients,
  getHospitalPatientPolicies,
  getInsuranceCompanies,
  uploadHospitalClaimDoc,
} from '../../api/hospitalApi'
import { runClaimPrediction } from '../../api/insuranceApi'
import type { Claim, InsuranceCompanyOption, PatientProfile, Policy } from '../../types'

export function HospitalInsurancePage() {
  const [claims, setClaims] = useState<Claim[]>([])
  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [companies, setCompanies] = useState<InsuranceCompanyOption[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [modalOpen, setModalOpen] = useState(false)
  const [patientId, setPatientId] = useState('')
  const [policies, setPolicies] = useState<Policy[]>([])
  const [policyId, setPolicyId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [amount, setAmount] = useState('')
  const [details, setDetails] = useState('')
  const [docFile, setDocFile] = useState<File | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [formErr, setFormErr] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const [c, p, comp] = await Promise.all([
        getHospitalClaims(),
        getPatients(),
        getInsuranceCompanies(),
      ])
      setClaims(c)
      setPatients(p)
      setCompanies(comp)
    } catch {
      setError('Unable to load hospital insurance claims.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handlePatientChange = async (uid: string) => {
    setPatientId(uid)
    setPolicyId('')
    if (!uid) {
      setPolicies([])
      return
    }
    try {
      const pols = await getHospitalPatientPolicies(uid)
      setPolicies(pols)
      if (pols.length > 0) {
        setPolicyId(pols[0].id)
        setCompanyId(pols[0].company_id)
      }
    } catch {
      setPolicies([])
    }
  }

  const handleSubmitClaim = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    setFormErr(null)
    try {
      const created = await createHospitalClaim({
        patient_id: patientId,
        policy_id: policyId || undefined,
        company_id: companyId || undefined,
        amount_claimed: Number(amount),
        treatment_details: details.trim(),
      })
      if (docFile) {
        await uploadHospitalClaimDoc(created.id, docFile)
      }
      await runClaimPrediction(created.id).catch(() => {})
      setModalOpen(false)
      setAmount('')
      setDetails('')
      setDocFile(null)
      await load()
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setFormErr(detail ?? 'Could not submit insurance claim.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-rose-600">{error}</p>

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">Submit claims to insurance providers and track real-time adjudication</p>
        <button
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-sky-600 to-teal-600 text-white text-sm font-semibold rounded-xl shadow-sm"
        >
          <Plus className="w-4 h-4" /> Submit Insurance Claim
        </button>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Claim #', 'Patient', 'Insurer', 'Policy', 'Claimed (₹)', 'AI Prediction', 'Status', 'Submitted'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {claims.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                    No hospital insurance claims submitted yet.
                  </td>
                </tr>
              ) : (
                claims.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">{c.claim_number ?? c.id.slice(0, 8)}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">{c.patient_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{c.company_name ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-500">{c.policy_number ?? '—'}</td>
                    <td className="px-4 py-3 font-semibold text-slate-800">₹{c.amount_claimed.toLocaleString()}</td>
                    <td className="px-4 py-3">
                      {c.predicted_status ? (
                        <StatusBadge status={c.predicted_status} />
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                    <td className="px-4 py-3 text-slate-500">{new Date(c.submitted_at).toLocaleDateString()}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-lg space-y-4 shadow-xl">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-sky-600" />
              <h3 className="text-base font-bold text-slate-900">Generate Insurance Claim Request</h3>
            </div>
            <form onSubmit={handleSubmitClaim} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Authorized Patient *</label>
                <select
                  required
                  value={patientId}
                  onChange={(e) => handlePatientChange(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                >
                  <option value="">Select patient…</option>
                  {patients.map((p) => (
                    <option key={p.user_id} value={p.user_id}>
                      {p.full_name} ({p.patient_number ?? p.user_id.slice(0, 6)})
                    </option>
                  ))}
                </select>
              </div>

              {policies.length > 0 ? (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Patient Policy</label>
                  <select
                    value={policyId}
                    onChange={(e) => {
                      const sel = policies.find((p) => p.id === e.target.value)
                      setPolicyId(e.target.value)
                      if (sel) setCompanyId(sel.company_id)
                    }}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  >
                    {policies.map((pol) => (
                      <option key={pol.id} value={pol.id}>
                        {pol.policy_number} — {pol.company_name} ({pol.coverage_type})
                      </option>
                    ))}
                  </select>
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Insurance Company *</label>
                  <select
                    required
                    value={companyId}
                    onChange={(e) => setCompanyId(e.target.value)}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  >
                    <option value="">Select insurance provider…</option>
                    {companies.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Claim Amount (₹) *</label>
                <input
                  type="number"
                  required
                  min={1}
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Treatment &amp; Diagnosis Details *</label>
                <textarea
                  required
                  rows={3}
                  value={details}
                  onChange={(e) => setDetails(e.target.value)}
                  placeholder="Describe procedures, tests, and clinical justification…"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Supporting Document (Optional)</label>
                <label className="flex items-center gap-2 px-3 py-2 border border-dashed border-slate-300 rounded-xl text-xs text-slate-600 cursor-pointer hover:bg-slate-50">
                  <Upload className="w-4 h-4 text-sky-600" />
                  <span>{docFile ? docFile.name : 'Attach hospital bill / discharge summary (PNG, JPG, PDF)'}</span>
                  <input
                    type="file"
                    accept=".png,.jpg,.jpeg,.pdf"
                    className="hidden"
                    onChange={(e) => setDocFile(e.target.files?.[0] ?? null)}
                  />
                </label>
              </div>

              {formErr && <p className="text-xs text-rose-600 font-medium">{formErr}</p>}

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 text-sm text-slate-600">
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 text-sm font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl disabled:opacity-50"
                >
                  {submitting ? 'Submitting…' : 'Submit Claim'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
