import { useEffect, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Sparkles, ShieldAlert, CheckCircle2, Upload, History } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { OCRResultViewer } from '../../components/ocr/OCRResultViewer'
import {
  getClaimById,
  updateClaimStatus,
  getClaimDocuments,
  uploadClaimDocument,
  runClaimPrediction,
  getClaimAuditLogs,
} from '../../api/insuranceApi'
import type { Claim, ClaimAuditLog, ClaimDocument, ClaimPrediction } from '../../types'

export function ClaimDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [claim, setClaim] = useState<Claim | null>(null)
  const [prediction, setPrediction] = useState<ClaimPrediction | null>(null)
  const [documents, setDocuments] = useState<ClaimDocument[]>([])
  const [auditLogs, setAuditLogs] = useState<ClaimAuditLog[]>([])
  const [loading, setLoading] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [actionMode, setActionMode] = useState<'approve' | 'reject' | 'info' | null>(null)
  const [approveAmount, setApproveAmount] = useState('')
  const [comment, setComment] = useState('')
  const [acting, setActing] = useState(false)

  const load = useCallback(async () => {
    if (!id) return
    try {
      const [c, docs, logs] = await Promise.all([
        getClaimById(id),
        getClaimDocuments(id),
        getClaimAuditLogs(id),
      ])
      setClaim(c)
      setPrediction(c.latest_prediction ?? null)
      setDocuments(docs)
      setAuditLogs(logs)
      setApproveAmount(c.amount_claimed?.toString() ?? '')
    } catch {
      setError('Could not load claim details.')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const handleRunPrediction = async () => {
    if (!id) return
    setPredicting(true)
    setError(null)
    try {
      const pred = await runClaimPrediction(id)
      setPrediction(pred)
      await load()
    } catch {
      setError('Could not run AI claim prediction.')
    } finally {
      setPredicting(false)
    }
  }

  const handleDecision = async () => {
    if (!id || !actionMode) return
    setActing(true)
    setError(null)
    try {
      const targetStatus =
        actionMode === 'approve'
          ? 'approved'
          : actionMode === 'reject'
            ? 'rejected'
            : 'additional_info_required'
      const updated = await updateClaimStatus(
        id,
        targetStatus,
        actionMode === 'reject' ? comment : undefined,
        actionMode === 'approve' ? parseFloat(approveAmount) : undefined,
        comment || undefined
      )
      setClaim(updated)
      setActionMode(null)
      setComment('')
      await load()
    } catch {
      setError('Could not update claim decision.')
    } finally {
      setActing(false)
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!id || !file) return
    setUploading(true)
    try {
      const doc = await uploadClaimDocument(id, file)
      setDocuments((prev) => [doc, ...prev])
    } catch {
      setError('Document upload failed.')
    } finally {
      setUploading(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (error && !claim) return <p className="text-sm text-rose-600">{error}</p>
  if (!claim) return <p className="text-sm text-slate-500">Claim not found.</p>

  const canAct = ['pending', 'under_review', 'manual_review', 'additional_info_required'].includes(claim.status)

  return (
    <div className="space-y-6 max-w-5xl">
      <button
        onClick={() => navigate('/insurance/claims')}
        className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-800"
      >
        <ArrowLeft className="w-4 h-4" /> Back to claims
      </button>

      {error && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Claim summary + Reviewer Decision */}
        <div className="lg:col-span-7 space-y-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-xs font-mono font-semibold text-sky-700">
                  {claim.claim_number ?? claim.id}
                </span>
                <h2 className="text-lg font-bold text-slate-900 mt-0.5">Claim Adjudication Details</h2>
              </div>
              <StatusBadge status={claim.status} />
            </div>

            <div className="grid grid-cols-2 gap-4 pt-2 border-t border-slate-100">
              <Detail label="Patient" value={`${claim.patient_name ?? '—'} (${claim.patient_number ?? '—'})`} />
              <Detail label="Hospital" value={claim.hospital_name ?? '—'} />
              <Detail label="Policy Number" value={claim.policy_number ?? '—'} />
              <Detail label="Submitted" value={new Date(claim.submitted_at).toLocaleDateString()} />
              <Detail label="Amount Claimed" value={`₹${claim.amount_claimed.toLocaleString()}`} />
              <Detail
                label="Amount Approved"
                value={claim.amount_approved != null ? `₹${claim.amount_approved.toLocaleString()}` : '—'}
              />
              {claim.treatment_details && (
                <div className="col-span-2">
                  <Detail label="Treatment & Diagnosis" value={claim.treatment_details} />
                </div>
              )}
              {claim.rejection_reason && (
                <div className="col-span-2 p-3 rounded-xl bg-rose-50 border border-rose-200">
                  <p className="text-xs font-semibold text-rose-700">Reviewer Rejection Reason</p>
                  <p className="text-sm text-rose-800 mt-0.5">{claim.rejection_reason}</p>
                </div>
              )}
              {claim.review_comments && (
                <div className="col-span-2 p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="text-xs font-semibold text-slate-600">Reviewer Comments</p>
                  <p className="text-sm text-slate-800 mt-0.5">{claim.review_comments}</p>
                </div>
              )}
            </div>

            {/* Authorized Human Reviewer Controls */}
            {canAct && actionMode === null && (
              <div className="pt-3 border-t border-slate-100">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2.5">
                  Authorized Reviewer Decision
                </p>
                <div className="flex flex-wrap gap-2.5">
                  <button
                    onClick={() => setActionMode('approve')}
                    className="px-4 py-2 text-sm font-semibold bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl"
                  >
                    Approve Claim
                  </button>
                  <button
                    onClick={() => setActionMode('info')}
                    className="px-4 py-2 text-sm font-semibold bg-amber-100 hover:bg-amber-200 text-amber-800 rounded-xl"
                  >
                    Request Additional Info
                  </button>
                  <button
                    onClick={() => setActionMode('reject')}
                    className="px-4 py-2 text-sm font-semibold bg-rose-100 hover:bg-rose-200 text-rose-700 rounded-xl"
                  >
                    Reject Claim
                  </button>
                </div>
              </div>
            )}

            {actionMode && (
              <div className="space-y-3 pt-3 border-t border-slate-100 bg-slate-50 p-4 rounded-xl">
                {actionMode === 'approve' && (
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Approved Amount (₹)</label>
                    <input
                      type="number"
                      value={approveAmount}
                      onChange={(e) => setApproveAmount(e.target.value)}
                      className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-xl"
                    />
                  </div>
                )}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    {actionMode === 'reject'
                      ? 'Rejection Reason *'
                      : actionMode === 'info'
                        ? 'Information / Documents Requested *'
                        : 'Reviewer Comments (Optional)'}
                  </label>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-xl"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={handleDecision}
                    disabled={acting || ((actionMode === 'reject' || actionMode === 'info') && !comment.trim())}
                    className="px-4 py-2 text-sm font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl disabled:opacity-50"
                  >
                    {acting ? 'Saving…' : 'Confirm Decision'}
                  </button>
                  <button
                    onClick={() => {
                      setActionMode(null)
                      setComment('')
                    }}
                    className="px-4 py-2 text-sm text-slate-600"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Supporting Documents */}
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Supporting Documents ({documents.length})</h3>
              <label className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-sky-50 text-sky-700 rounded-xl cursor-pointer hover:bg-sky-100">
                <Upload className="w-3.5 h-3.5" />
                {uploading ? 'Uploading…' : 'Upload Document'}
                <input type="file" accept=".png,.jpg,.jpeg,.pdf" className="hidden" onChange={handleFileUpload} />
              </label>
            </div>

            {documents.length === 0 ? (
              <p className="text-sm text-slate-400">No supporting documents attached yet.</p>
            ) : (
              documents.map((doc) => (
                <div key={doc.id} className="border border-slate-200 rounded-xl p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-semibold text-slate-800">{doc.file_name || doc.file_path}</p>
                    <span className="text-xs text-slate-400">{new Date(doc.uploaded_at).toLocaleDateString()}</span>
                  </div>
                  {doc.ocr_text && (
                    <OCRResultViewer
                      result={{
                        raw_text: doc.ocr_text,
                        confidence: Math.round(doc.ocr_confidence ?? 90),
                        uncertain_fields: [],
                      }}
                      onConfirm={() => {}}
                      readOnly
                    />
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right: AI Claim Prediction Workbench + Audit Trail */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-sky-600" />
                <h3 className="text-sm font-bold text-slate-900">AI Claim Prediction</h3>
              </div>
              <button
                onClick={handleRunPrediction}
                disabled={predicting}
                className="px-3 py-1.5 text-xs font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl disabled:opacity-50"
              >
                {predicting ? 'Analyzing…' : prediction ? 'Re-run Prediction' : 'Run Prediction'}
              </button>
            </div>

            <p className="text-[11px] text-slate-500 bg-sky-50/70 border border-sky-100 rounded-xl p-2.5">
              Advisory AI assessment only. Final approval or rejection rests strictly with the authorized insurance reviewer.
            </p>

            {prediction ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                  <div>
                    <p className="text-xs text-slate-500">Predicted Outcome</p>
                    <div className="mt-1"><StatusBadge status={prediction.predicted_outcome} /></div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-500">Risk Level</p>
                    <div className="mt-1"><StatusBadge status={prediction.risk_level} /></div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="p-3 rounded-xl border border-slate-100 bg-slate-50/50">
                    <p className="text-xs text-slate-500">Model Confidence</p>
                    <p className="font-bold text-slate-900 mt-0.5">
                      {prediction.confidence != null
                        ? `${Math.round(prediction.confidence * 100)}%`
                        : 'Rule-based only'}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl border border-slate-100 bg-slate-50/50">
                    <p className="text-xs text-slate-500">Recommended Limit</p>
                    <p className="font-bold text-slate-900 mt-0.5">
                      {prediction.recommended_amount != null
                        ? `₹${prediction.recommended_amount.toLocaleString()}`
                        : '—'}
                    </p>
                  </div>
                </div>

                {prediction.risk_indicators?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-slate-600 mb-1.5">Risk Indicators &amp; Flags</p>
                    <ul className="space-y-1.5">
                      {prediction.risk_indicators.map((ind, idx) => (
                        <li key={idx} className="flex items-start gap-2 text-xs text-slate-700">
                          {prediction.is_eligible ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                          ) : (
                            <ShieldAlert className="w-3.5 h-3.5 text-rose-500 shrink-0 mt-0.5" />
                          )}
                          <span>{ind}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {prediction.contributing_factors?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-slate-600 mb-1.5">Contributing Factors</p>
                    <div className="space-y-2">
                      {prediction.contributing_factors.map((f, idx) => (
                        <div key={idx} className="p-2.5 rounded-xl bg-slate-50 border border-slate-100 text-xs">
                          <div className="flex items-center justify-between font-semibold text-slate-800">
                            <span>{f.factor}</span>
                            <span
                              className={
                                f.impact === 'positive'
                                  ? 'text-emerald-600'
                                  : f.impact === 'negative'
                                    ? 'text-rose-600'
                                    : 'text-amber-600'
                              }
                            >
                              {f.impact}
                            </span>
                          </div>
                          <p className="text-slate-500 mt-0.5">{f.detail}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <p className="text-[11px] text-slate-400">
                  Engine: {prediction.model_name ?? 'the-cure-claim-assessor'} •{' '}
                  {new Date(prediction.created_at).toLocaleString()}
                </p>
              </div>
            ) : (
              <p className="text-sm text-slate-400 py-4 text-center">
                No prediction recorded yet. Click &ldquo;Run Prediction&rdquo; to evaluate policy &amp; claim risk.
              </p>
            )}
          </div>

          {/* Audit Trail */}
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
            <div className="flex items-center gap-2">
              <History className="w-4 h-4 text-slate-500" />
              <h3 className="text-sm font-bold text-slate-900">Decision Audit Trail</h3>
            </div>
            {auditLogs.length === 0 ? (
              <p className="text-xs text-slate-400">No audit entries yet.</p>
            ) : (
              <div className="space-y-2.5">
                {auditLogs.map((log) => (
                  <div key={log.id} className="p-3 rounded-xl bg-slate-50 border border-slate-100 text-xs">
                    <div className="flex items-center justify-between font-semibold text-slate-800">
                      <span>{log.action.replace(/_/g, ' ')}</span>
                      <span className="text-[11px] font-normal text-slate-400">
                        {new Date(log.created_at).toLocaleString()}
                      </span>
                    </div>
                    {log.comments && <p className="text-slate-600 mt-1">{log.comments}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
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
