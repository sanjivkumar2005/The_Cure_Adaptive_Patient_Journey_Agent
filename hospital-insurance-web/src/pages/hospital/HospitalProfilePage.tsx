import { useEffect, useState } from 'react'
import { Building2, Save } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { getHospitalProfile, updateHospitalProfile } from '../../api/hospitalApi'
import type { Hospital } from '../../types'

export function HospitalProfilePage() {
  const [hospital, setHospital] = useState<Hospital | null>(null)
  const [form, setForm] = useState({
    name: '',
    address: '',
    city: '',
    phone: '',
    email: '',
    description: '',
    departmentsText: '',
    facilitiesText: '',
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  useEffect(() => {
    getHospitalProfile()
      .then((h) => {
        setHospital(h)
        setForm({
          name: h.name ?? '',
          address: h.address ?? '',
          city: h.city ?? '',
          phone: h.phone ?? '',
          email: h.email ?? '',
          description: h.description ?? '',
          departmentsText: (h.departments ?? []).join(', '),
          facilitiesText: (h.facilities ?? []).join(', '),
        })
      })
      .finally(() => setLoading(false))
  }, [])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setMsg(null)
    try {
      const updated = await updateHospitalProfile({
        name: form.name.trim(),
        address: form.address.trim(),
        city: form.city.trim(),
        phone: form.phone.trim(),
        email: form.email.trim(),
        description: form.description.trim(),
        departments: form.departmentsText.split(',').map((s) => s.trim()).filter(Boolean),
        facilities: form.facilitiesText.split(',').map((s) => s.trim()).filter(Boolean),
      })
      setHospital(updated)
      setMsg('Hospital profile updated successfully.')
    } catch {
      setMsg('Could not update hospital profile.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (!hospital) return <p className="text-sm text-rose-600">Hospital profile not found.</p>

  return (
    <div className="max-w-3xl space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <div className="flex items-center gap-3 pb-4 border-b border-slate-100 mb-5">
          <div className="w-11 h-11 rounded-2xl bg-sky-50 text-sky-600 flex items-center justify-center">
            <Building2 className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-base font-bold text-slate-900">{hospital.name}</h2>
            <p className="text-xs text-slate-500">
              Reg: {hospital.registration_number} • {hospital.active_doctors_count} Active Doctors
            </p>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Hospital Name</label>
              <input
                required
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">City</label>
              <input
                value={form.city}
                onChange={(e) => setForm((f) => ({ ...f, city: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
              <input
                value={form.phone}
                onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Contact Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Address</label>
              <input
                value={form.address}
                onChange={(e) => setForm((f) => ({ ...f, address: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Description</label>
              <textarea
                rows={3}
                value={form.description}
                onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Departments (comma separated)</label>
              <input
                value={form.departmentsText}
                onChange={(e) => setForm((f) => ({ ...f, departmentsText: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Facilities (comma separated)</label>
              <input
                value={form.facilitiesText}
                onChange={(e) => setForm((f) => ({ ...f, facilitiesText: e.target.value }))}
                className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          {msg && <p className="text-sm font-medium text-teal-700">{msg}</p>}

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold rounded-xl"
          >
            <Save className="w-4 h-4" /> {saving ? 'Saving…' : 'Save Profile'}
          </button>
        </form>
      </div>
    </div>
  )
}
