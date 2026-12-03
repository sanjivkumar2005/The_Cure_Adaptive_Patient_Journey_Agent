import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Column } from '../../components/ui/DataTable'
import { DataTable } from '../../components/ui/DataTable'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { getPatients } from '../../api/hospitalApi'
import type { PatientProfile } from '../../types'

export function PatientsPage() {
  const navigate = useNavigate()
  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getPatients()
      .then(setPatients)
      .catch(() => setError('Could not load data. Please try again.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-red-600">{error}</p>

  const columns: Column<PatientProfile>[] = [
    { key: 'full_name', header: 'Name' },
    {
      key: 'date_of_birth',
      header: 'Date of Birth',
      render: (row) =>
        row.date_of_birth ? new Date(row.date_of_birth).toLocaleDateString() : '—',
    },
    {
      key: 'blood_type',
      header: 'Blood Type',
      render: (row) => row.blood_type ?? '—',
    },
    {
      key: 'phone',
      header: 'Phone',
      render: (row) => row.phone ?? '—',
    },
  ]

  return (
    <DataTable<PatientProfile>
      columns={columns}
      data={patients}
      onRowClick={(row) => navigate(`/hospital/patients/${row.id}`)}
      searchKeys={['full_name']}
      emptyMessage="No patients found."
    />
  )
}
