import { useEffect, useState } from 'react'
import type { Column } from '../../components/ui/DataTable'
import { DataTable } from '../../components/ui/DataTable'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import { getPolicies } from '../../api/insuranceApi'
import type { Policy } from '../../types'

export function PoliciesPage() {
  const [policies, setPolicies] = useState<Policy[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getPolicies()
      .then(setPolicies)
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-red-600">{error}</p>

  const columns: Column<Policy>[] = [
    { key: 'patient_name', header: 'Patient Name', render: (row) => row.patient_name ?? '—' },
    { key: 'policy_number', header: 'Policy Number' },
    { key: 'coverage_type', header: 'Coverage Type' },
    {
      key: 'valid_from',
      header: 'Valid From',
      render: (row) => new Date(row.valid_from).toLocaleDateString(),
    },
    {
      key: 'valid_until',
      header: 'Valid Until',
      render: (row) => new Date(row.valid_until).toLocaleDateString(),
    },
    {
      key: 'is_active',
      header: 'Status',
      render: (row) => <StatusBadge status={row.is_active ? 'active' : 'inactive'} />,
    },
  ]

  return (
    <DataTable<Policy>
      columns={columns}
      data={policies}
      searchKeys={['patient_name', 'policy_number']}
      emptyMessage="No policies found."
    />
  )
}
