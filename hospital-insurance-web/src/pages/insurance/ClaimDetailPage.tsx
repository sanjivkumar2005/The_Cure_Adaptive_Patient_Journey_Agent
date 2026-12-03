import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { OCRResultViewer } from '../../components/ocr/OCRResultViewer'
import { DocumentUpload } from '../../components/ocr/DocumentUpload'
import { getClaimById, updateClaimStatus, getClaimDocuments, uploadClaimDocument } from '../../api/insuranceApi'
import type { Claim, ClaimDocument, OCRResult } from '../../types'

export function ClaimDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [claim, setClaim] = useState<Claim | null>(null)
  const [documents, setDocuments] = useState<ClaimDocument[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [actionMode, setActionMode] = useState<'approve' | 'reject' | null>(null)
  const [approveAmount, setApproveAmount] = useState('')
  const [rejectReason, setRejectReason] = useState('')
  const [acting, setActing] = useState(false)

  useEffect(() => {
    if (!id) return
    Promise.all([getClaimById(id), getClaimDocuments(id)])
      .then(([c, docs]) => {
        setClaim(c)
        setDocuments(docs)
        setApproveAmount(c.amount_claimed?.toString() ?? '')
      })
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [id])

  const handleAction = async () => {
    if (!id || !actionMode) return
    setActing(true)
    try {
      const updated = await updateClaimStatus(
        id,
        actionMode === 'approve' ? 'approved' : 'rejected',
        actionMode === 'reject' ? rejectReason : undefined,
        actionMode === 'approve' ? parseFloat(approveAmount) : undefined
      )
      setClaim(updated)
      setActionMode(null)
    } catch {
      setError('Could not update claim. Please try again.')
    } finally {
      setActing(false)
    }
  }

  const handleDocumentUpload = async (result: OCRResult) => {
    if (!id) return
    try {
      const form = new FormData()
      form.append('ocr_text', result.raw_text)
      form.append('confidence', String(result.confidence))
      const doc = await uploadClaimDocument(id, form)
      setDocuments((prev) => [...prev, doc])
    } catch {
      // ignore
    }
  }

  if (loading) return <LoadingSpinner />
  if (error || !claim) return <p className="text-sm text-red-600">{error ?? 'Claim not found.'}</p>

  const canAct = claim.status === 'pending' || claim.status === 'under_review'

  return (
    <div className="space-y-5 max-w-2xl">
      <button
        onClick={() => navigate('/insurance/claims')}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
      >
        <ArrowLeft className="w-4 h-4" /> Back to claims
      </button>

      {/* Summary */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
        <div className="flex items-start justify-between">
          <h2 className="text-base font-semibold text-gray-900">Claim Details</h2>
          <StatusBadge status={claim.status} />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Detail label="Patient" value={claim.patient_name ?? '—'} />
          <Detail label="Policy number" value={claim.policy_number ?? '—'} />
          <Detail label="Amount claimed" value={claim.amount_claimed != null ? `$${claim.amount_claimed.toLocaleString()}` : '—'} />
          <Detail label="Amount approved" value={claim.amount_approved != null ? `$${claim.amount_approved.toLocaleString()}` : '—'} />
          <Detail label="Submitted" value={new Date(claim.submitted_at).toLocaleDateString()} />
          {claim.reviewed_at && (
            <Detail label="Reviewed" value={new Date(claim.reviewed_at).toLocaleDateString()} />
          )}
          {claim.rejection_reason && (
            <div className="col-span-2">
              <p className="text-xs text-gray-500">Rejection reason</p>
              <p className="text-sm text-red-700">{claim.rejection_reason}</p>
            </div>
          )}
        </div>

        {/* Action buttons */}
        {canAct && actionMode === null && (
          <div className="flex gap-3 pt-2">
            <button
              onClick={() => setActionMode('approve')}
              className="px-4 py-2 text-sm font-medium bg-green-600 hover:bg-green-700 text-white rounded-lg"
            >
              Approve
            </button>
            <button
              onClick={() => setActionMode('reject')}
              className="px-4 py-2 text-sm font-medium bg-red-100 hover:bg-red-200 text-red-700 rounded-lg"
            >
              Reject
            </button>
          </div>
        )}

        {actionMode === 'approve' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Amount to approve ($)</label>
              <input
                type="number"
                value={approveAmount}
                onChange={(e) => setApproveAmount(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500/30"
              />
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleAction}
                disabled={acting}
                className="px-4 py-2 text-sm font-medium bg-green-600 hover:bg-green-700 text-white rounded-lg disabled:opacity-50"
              >
                Confirm Approval
              </button>
              <button
                onClick={() => setActionMode(null)}
                className="px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-900"
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {actionMode === 'reject' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Reason for rejection</label>
              <textarea
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                rows={3}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500/30 resize-none"
              />
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleAction}
                disabled={acting || !rejectReason.trim()}
                className="px-4 py-2 text-sm font-medium bg-red-600 hover:bg-red-700 text-white rounded-lg disabled:opacity-50"
              >
                Confirm Rejection
              </button>
              <button
                onClick={() => setActionMode(null)}
                className="px-4 py-2 text-sm font-medium text-gray-600 hover:text-gray-900"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Documents */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-900">Supporting Documents</h3>

        {documents.length === 0 ? (
          <p className="text-sm text-gray-400">No documents uploaded.</p>
        ) : (
          documents.map((doc) => (
            <div key={doc.id} className="border border-gray-200 rounded-lg p-4 space-y-3">
              <p className="text-sm font-medium text-gray-700">{doc.file_name}</p>
              {doc.ocr_text && (
                <OCRResultViewer
                  result={{
                    raw_text: doc.ocr_text,
                    confidence: doc.ocr_confidence ?? 100,
                    uncertain_fields: [],
                  }}
                  onConfirm={() => {}}
                  readOnly
                />
              )}
            </div>
          ))
        )}

        <div className="border-t border-gray-100 pt-4">
          <h4 className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-3">Upload document</h4>
          <DocumentUpload onResult={handleDocumentUpload} label="Supporting document" />
        </div>
      </div>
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
