interface StatusBadgeProps {
  status: string
}

const statusStyles: Record<string, string> = {
  pending: 'bg-amber-50 text-amber-800 ring-1 ring-amber-600/20',
  confirmed: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  approved: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  eligible: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  low: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  rejected: 'bg-rose-50 text-rose-800 ring-1 ring-rose-600/20',
  ineligible: 'bg-rose-50 text-rose-800 ring-1 ring-rose-600/20',
  high: 'bg-rose-50 text-rose-800 ring-1 ring-rose-600/20',
  cancelled: 'bg-slate-100 text-slate-700 ring-1 ring-slate-500/20',
  completed: 'bg-sky-50 text-sky-800 ring-1 ring-sky-600/20',
  paid: 'bg-teal-50 text-teal-800 ring-1 ring-teal-600/20',
  under_review: 'bg-indigo-50 text-indigo-800 ring-1 ring-indigo-600/20',
  manual_review: 'bg-amber-50 text-amber-800 ring-1 ring-amber-600/20',
  medium: 'bg-amber-50 text-amber-800 ring-1 ring-amber-600/20',
  additional_info_required: 'bg-orange-50 text-orange-800 ring-1 ring-orange-600/20',
  pending_verification: 'bg-amber-50 text-amber-800 ring-1 ring-amber-600/20',
  verified: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  active: 'bg-emerald-50 text-emerald-800 ring-1 ring-emerald-600/20',
  inactive: 'bg-slate-100 text-slate-600 ring-1 ring-slate-400/20',
}

const statusLabels: Record<string, string> = {
  pending: 'Pending',
  confirmed: 'Confirmed',
  approved: 'Approved',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
  completed: 'Completed',
  paid: 'Paid',
  under_review: 'Under Review',
  manual_review: 'Manual Review',
  additional_info_required: 'Info Requested',
  pending_verification: 'Pending Verification',
  verified: 'Verified',
  active: 'Active',
  inactive: 'Inactive',
  eligible: 'Eligible (AI)',
  ineligible: 'Ineligible (AI)',
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const key = (status ?? 'unknown').toLowerCase()
  const style = statusStyles[key] ?? 'bg-slate-100 text-slate-700 ring-1 ring-slate-400/20'
  const label = statusLabels[key] ?? key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${style}`}>
      {label}
    </span>
  )
}
