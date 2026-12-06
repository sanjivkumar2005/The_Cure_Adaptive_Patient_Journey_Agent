import axiosClient from './axiosClient'
import type {
  Claim,
  ClaimAuditLog,
  ClaimDocument,
  ClaimPrediction,
  ClaimStatusDistribution,
  InsuranceDashboardStats,
  MonthlyClaimOverview,
  Policy,
} from '../types'

export async function getDashboardStats(): Promise<InsuranceDashboardStats> {
  const res = await axiosClient.get<InsuranceDashboardStats>('/api/insurance/dashboard/stats')
  return res.data
}

export async function getClaimStatusDistribution(): Promise<ClaimStatusDistribution[]> {
  const res = await axiosClient.get<ClaimStatusDistribution[]>('/api/insurance/dashboard/claim-distribution')
  return res.data
}

export async function getMonthlyClaimsOverview(): Promise<MonthlyClaimOverview[]> {
  const res = await axiosClient.get<MonthlyClaimOverview[]>('/api/insurance/dashboard/monthly')
  return res.data
}

export async function getClaims(filters?: Record<string, string>): Promise<Claim[]> {
  const res = await axiosClient.get<Claim[]>('/api/insurance/claims', { params: filters ?? {} })
  return res.data
}

export async function getClaimById(id: string): Promise<Claim> {
  const res = await axiosClient.get<Claim>(`/api/insurance/claims/${id}`)
  return res.data
}

export async function updateClaimStatus(
  id: string,
  status: string,
  reason?: string,
  amountApproved?: number,
  reviewComments?: string
): Promise<Claim> {
  const res = await axiosClient.put<Claim>(`/api/insurance/claims/${id}/status`, {
    status,
    rejection_reason: reason,
    amount_approved: amountApproved,
    review_comments: reviewComments,
  })
  return res.data
}

export async function runClaimPrediction(claimId: string): Promise<ClaimPrediction> {
  const res = await axiosClient.post<ClaimPrediction>(`/api/insurance/claims/${claimId}/predict`)
  return res.data
}

export async function getClaimPredictions(claimId: string): Promise<ClaimPrediction[]> {
  const res = await axiosClient.get<ClaimPrediction[]>(`/api/insurance/claims/${claimId}/predictions`)
  return res.data
}

export async function getClaimAuditLogs(claimId: string): Promise<ClaimAuditLog[]> {
  const res = await axiosClient.get<ClaimAuditLog[]>(`/api/insurance/claims/${claimId}/audit-logs`)
  return res.data
}

export async function getClaimDocuments(claimId: string): Promise<ClaimDocument[]> {
  const res = await axiosClient.get<ClaimDocument[]>(`/api/insurance/claims/${claimId}/documents`)
  return res.data
}

export async function uploadClaimDocument(claimId: string, file: File): Promise<ClaimDocument> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await axiosClient.post<ClaimDocument>(`/api/insurance/claims/${claimId}/documents`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function getPolicies(filters?: Record<string, string>): Promise<Policy[]> {
  const res = await axiosClient.get<Policy[]>('/api/insurance/policies', { params: filters ?? {} })
  return res.data
}
