import { useEffect, useState, useCallback } from 'react'
import { Plus, Search, Edit2, Power, CalendarClock, Archive, Eye } from 'lucide-react'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import {
  getDoctors,
  createDoctor,
  updateDoctor,
  toggleDoctorStatus,
  archiveDoctor,
  getDoctorAvailability,
  updateDoctorAvailability,
} from '../../api/hospitalApi'
import type { Doctor, DoctorAvailabilitySlot } from '../../types'

const SPECIALTIES = [
  'All',
  'General Medicine',
  'Cardiology',
  'Neurology',
  'Orthopedics',
  'Pediatrics',
  'Dermatology',
  'ENT',
  'Pulmonology',
  'Ophthalmology',
  'Gynecology',
  'Endocrinology',
]

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export function DoctorsPage() {
  const [doctors, setDoctors] = useState<Doctor[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [specFilter, setSpecFilter] = useState('All')
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all')

  // Add / Edit modal
  const [modalOpen, setModalOpen] = useState(false)
  const [editingDoctor, setEditingDoctor] = useState<Doctor | null>(null)
  const [formState, setFormState] = useState({
    full_name: '',
    email: '',
    password: 'Doctor@2024',
    specialisation: 'General Medicine',
    department: 'General Medicine',
    qualification: 'MBBS, MD',
    experience_years: '5',
    consultation_fee: '500',
    license_number: '',
    phone: '',
    bio: '',
  })
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  // Availability modal
  const [availDoctor, setAvailDoctor] = useState<Doctor | null>(null)
  const [slots, setSlots] = useState<DoctorAvailabilitySlot[]>([])
  const [savingSlots, setSavingSlots] = useState(false)

  // Profile preview modal
  const [viewDoctor, setViewDoctor] = useState<Doctor | null>(null)

  const load = useCallback(async () => {
    try {
      setError(null)
      const list = await getDoctors()
      setDoctors(list)
    } catch {
      setError('Unable to load hospital doctors.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const openAdd = () => {
    setEditingDoctor(null)
    setFormState({
      full_name: '',
      email: '',
      password: 'Doctor@2024',
      specialisation: 'General Medicine',
      department: 'General Medicine',
      qualification: 'MBBS, MD',
      experience_years: '5',
      consultation_fee: '500',
      license_number: '',
      phone: '',
      bio: '',
    })
    setFormError(null)
    setModalOpen(true)
  }

  const openEdit = (d: Doctor) => {
    setEditingDoctor(d)
    setFormState({
      full_name: d.full_name,
      email: d.email ?? '',
      password: '',
      specialisation: d.specialisation ?? 'General Medicine',
      department: d.department ?? d.specialisation ?? 'General Medicine',
      qualification: d.qualification ?? '',
      experience_years: String(d.experience_years ?? 0),
      consultation_fee: String(d.consultation_fee ?? 500),
      license_number: d.license_number ?? '',
      phone: d.phone ?? '',
      bio: d.bio ?? '',
    })
    setFormError(null)
    setModalOpen(true)
  }

  const handleSaveDoctor = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setFormError(null)
    try {
      if (editingDoctor) {
        const updated = await updateDoctor(editingDoctor.id, {
          full_name: formState.full_name.trim(),
          specialisation: formState.specialisation,
          department: formState.department,
          qualification: formState.qualification,
          experience_years: Number(formState.experience_years) || 0,
          consultation_fee: Number(formState.consultation_fee) || 0,
          license_number: formState.license_number || undefined,
          phone: formState.phone || undefined,
          bio: formState.bio || undefined,
        })
        setDoctors((prev) => prev.map((d) => (d.id === updated.id ? updated : d)))
      } else {
        const created = await createDoctor({
          email: formState.email.trim(),
          password: formState.password || 'Doctor@2024',
          full_name: formState.full_name.trim(),
          specialisation: formState.specialisation,
          department: formState.department,
          qualification: formState.qualification,
          experience_years: Number(formState.experience_years) || 0,
          consultation_fee: Number(formState.consultation_fee) || 0,
          license_number: formState.license_number || undefined,
          phone: formState.phone || undefined,
          bio: formState.bio || undefined,
          is_active: true,
          is_available: true,
        })
        setDoctors((prev) => [created, ...prev])
      }
      setModalOpen(false)
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setFormError(detail ?? 'Could not save doctor.')
    } finally {
      setSaving(false)
    }
  }

  const handleToggleStatus = async (d: Doctor) => {
    try {
      const updated = await toggleDoctorStatus(d.id, !d.is_active)
      setDoctors((prev) => prev.map((item) => (item.id === d.id ? updated : item)))
    } catch {
      // ignore
    }
  }

  const handleArchive = async (d: Doctor) => {
    if (!window.confirm(`Deactivate and archive ${d.full_name}?`)) return
    try {
      const updated = await archiveDoctor(d.id)
      setDoctors((prev) => prev.map((item) => (item.id === d.id ? updated : item)))
    } catch {
      // ignore
    }
  }

  const openAvailability = async (d: Doctor) => {
    setAvailDoctor(d)
    try {
      const list = await getDoctorAvailability(d.id)
      setSlots(list)
    } catch {
      setSlots([])
    }
  }

  const handleSaveAvailability = async () => {
    if (!availDoctor) return
    setSavingSlots(true)
    try {
      const saved = await updateDoctorAvailability(availDoctor.id, slots)
      setSlots(saved)
      setAvailDoctor(null)
    } finally {
      setSavingSlots(false)
    }
  }

  const filtered = doctors.filter((d) => {
    if (statusFilter === 'active' && !d.is_active) return false
    if (statusFilter === 'inactive' && d.is_active) return false
    if (specFilter !== 'All' && d.specialisation?.toLowerCase() !== specFilter.toLowerCase()) return false
    if (search.trim()) {
      const q = search.toLowerCase()
      return (
        d.full_name.toLowerCase().includes(q) ||
        (d.specialisation ?? '').toLowerCase().includes(q) ||
        (d.license_number ?? '').toLowerCase().includes(q)
      )
    }
    return true
  })

  if (loading) return <LoadingSpinner />
  if (error) return <p className="text-sm text-rose-600">{error}</p>

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search doctors by name, specialty, license…"
              className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30"
            />
          </div>

          <select
            value={specFilter}
            onChange={(e) => setSpecFilter(e.target.value)}
            className="px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl"
          >
            {SPECIALTIES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as 'all' | 'active' | 'inactive')}
            className="px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl"
          >
            <option value="all">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
          </select>
        </div>

        <button
          onClick={openAdd}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-sky-600 to-teal-600 hover:from-sky-700 hover:to-teal-700 text-white text-sm font-semibold rounded-xl shadow-sm"
        >
          <Plus className="w-4 h-4" /> Add Doctor
        </button>
      </div>

      {/* Doctors Table */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Doctor', 'Specialization', 'Qualification', 'Experience', 'Fee (₹)', 'Status', 'Actions'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    No doctors match your filters.
                  </td>
                </tr>
              ) : (
                filtered.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-slate-900">{d.full_name}</p>
                      <p className="text-xs text-slate-500">{d.email || d.license_number || '—'}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{d.specialisation ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{d.qualification ?? '—'}</td>
                    <td className="px-4 py-3 text-slate-600">{d.experience_years} yrs</td>
                    <td className="px-4 py-3 font-medium text-slate-800">
                      {d.consultation_fee != null ? `₹${d.consultation_fee.toLocaleString()}` : '—'}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={d.is_active ? 'active' : 'inactive'} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => setViewDoctor(d)}
                          title="View profile"
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => openEdit(d)}
                          title="Edit doctor"
                          className="p-1.5 rounded-lg text-sky-600 hover:bg-sky-50"
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => openAvailability(d)}
                          title="Manage availability"
                          className="p-1.5 rounded-lg text-teal-600 hover:bg-teal-50"
                        >
                          <CalendarClock className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleToggleStatus(d)}
                          title={d.is_active ? 'Deactivate' : 'Activate'}
                          className={`p-1.5 rounded-lg ${
                            d.is_active ? 'text-amber-600 hover:bg-amber-50' : 'text-emerald-600 hover:bg-emerald-50'
                          }`}
                        >
                          <Power className="w-4 h-4" />
                        </button>
                        {d.is_active && (
                          <button
                            onClick={() => handleArchive(d)}
                            title="Archive doctor"
                            className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50"
                          >
                            <Archive className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add/Edit Doctor Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto shadow-xl">
            <h3 className="text-base font-bold text-slate-900 mb-4">
              {editingDoctor ? `Edit ${editingDoctor.full_name}` : 'Add New Doctor'}
            </h3>
            <form onSubmit={handleSaveDoctor} className="space-y-3.5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
                  <input
                    required
                    value={formState.full_name}
                    onChange={(e) => setFormState((s) => ({ ...s, full_name: e.target.value }))}
                    placeholder="Dr. Arjun Kumar"
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                {!editingDoctor && (
                  <>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">Email *</label>
                      <input
                        type="email"
                        required
                        value={formState.email}
                        onChange={(e) => setFormState((s) => ({ ...s, email: e.target.value }))}
                        className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-600 mb-1">Initial Password *</label>
                      <input
                        type="password"
                        required
                        minLength={8}
                        value={formState.password}
                        onChange={(e) => setFormState((s) => ({ ...s, password: e.target.value }))}
                        className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                      />
                    </div>
                  </>
                )}

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Specialization *</label>
                  <select
                    value={formState.specialisation}
                    onChange={(e) => setFormState((s) => ({ ...s, specialisation: e.target.value, department: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  >
                    {SPECIALTIES.filter((s) => s !== 'All').map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Qualification</label>
                  <input
                    value={formState.qualification}
                    onChange={(e) => setFormState((s) => ({ ...s, qualification: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Experience (Years)</label>
                  <input
                    type="number"
                    min={0}
                    value={formState.experience_years}
                    onChange={(e) => setFormState((s) => ({ ...s, experience_years: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Consultation Fee (₹)</label>
                  <input
                    type="number"
                    min={0}
                    value={formState.consultation_fee}
                    onChange={(e) => setFormState((s) => ({ ...s, consultation_fee: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">License Number</label>
                  <input
                    value={formState.license_number}
                    onChange={(e) => setFormState((s) => ({ ...s, license_number: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
                  <input
                    value={formState.phone}
                    onChange={(e) => setFormState((s) => ({ ...s, phone: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Bio</label>
                  <textarea
                    rows={2}
                    value={formState.bio}
                    onChange={(e) => setFormState((s) => ({ ...s, bio: e.target.value }))}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
                  />
                </div>
              </div>

              {formError && <p className="text-xs text-rose-600 font-medium">{formError}</p>}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 text-sm text-slate-600 hover:text-slate-900"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 text-sm font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-xl disabled:opacity-50"
                >
                  {saving ? 'Saving…' : editingDoctor ? 'Save Changes' : 'Create Doctor'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Availability Modal */}
      {availDoctor && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Availability — {availDoctor.full_name}</h3>
              <button
                onClick={() =>
                  setSlots((prev) => [
                    ...prev,
                    { day_of_week: 0, start_time: '09:00', end_time: '13:00', slot_duration_minutes: 30, is_active: true },
                  ])
                }
                className="text-xs font-semibold text-sky-600 hover:underline"
              >
                + Add Window
              </button>
            </div>

            {slots.length === 0 ? (
              <p className="text-sm text-slate-400">No schedule windows configured yet.</p>
            ) : (
              <div className="space-y-2">
                {slots.map((slot, idx) => (
                  <div key={idx} className="grid grid-cols-12 gap-2 items-center bg-slate-50 p-2.5 rounded-xl">
                    <select
                      value={slot.day_of_week}
                      onChange={(e) => {
                        const val = Number(e.target.value)
                        setSlots((prev) => prev.map((s, i) => (i === idx ? { ...s, day_of_week: val } : s)))
                      }}
                      className="col-span-4 px-2 py-1.5 text-xs border border-slate-200 rounded-lg bg-white"
                    >
                      {DAYS.map((d, dIdx) => (
                        <option key={d} value={dIdx}>{d}</option>
                      ))}
                    </select>
                    <input
                      type="time"
                      value={slot.start_time}
                      onChange={(e) =>
                        setSlots((prev) => prev.map((s, i) => (i === idx ? { ...s, start_time: e.target.value } : s)))
                      }
                      className="col-span-3 px-2 py-1.5 text-xs border border-slate-200 rounded-lg bg-white"
                    />
                    <input
                      type="time"
                      value={slot.end_time}
                      onChange={(e) =>
                        setSlots((prev) => prev.map((s, i) => (i === idx ? { ...s, end_time: e.target.value } : s)))
                      }
                      className="col-span-3 px-2 py-1.5 text-xs border border-slate-200 rounded-lg bg-white"
                    />
                    <button
                      type="button"
                      onClick={() => setSlots((prev) => prev.filter((_, i) => i !== idx))}
                      className="col-span-2 text-xs text-rose-600 hover:underline"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setAvailDoctor(null)} className="px-4 py-2 text-sm text-slate-600">
                Cancel
              </button>
              <button
                onClick={handleSaveAvailability}
                disabled={savingSlots}
                className="px-4 py-2 text-sm font-semibold bg-teal-600 hover:bg-teal-700 text-white rounded-xl"
              >
                {savingSlots ? 'Saving…' : 'Save Schedule'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Profile Preview Modal */}
      {viewDoctor && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-md space-y-4 shadow-xl">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold text-slate-900">{viewDoctor.full_name}</h3>
                <p className="text-sm text-sky-600 font-medium">{viewDoctor.specialisation}</p>
              </div>
              <StatusBadge status={viewDoctor.is_active ? 'active' : 'inactive'} />
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><p className="text-xs text-slate-500">Qualification</p><p className="font-medium">{viewDoctor.qualification || '—'}</p></div>
              <div><p className="text-xs text-slate-500">Experience</p><p className="font-medium">{viewDoctor.experience_years} years</p></div>
              <div><p className="text-xs text-slate-500">Consultation Fee</p><p className="font-medium">₹{viewDoctor.consultation_fee ?? '—'}</p></div>
              <div><p className="text-xs text-slate-500">License</p><p className="font-medium">{viewDoctor.license_number || '—'}</p></div>
            </div>
            {viewDoctor.bio && <p className="text-sm text-slate-600 bg-slate-50 p-3 rounded-xl">{viewDoctor.bio}</p>}
            <div className="flex justify-end">
              <button onClick={() => setViewDoctor(null)} className="px-4 py-2 text-sm font-semibold bg-slate-900 text-white rounded-xl">
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
