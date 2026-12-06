import { useEffect, useState, useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Plus, Trash2, CheckCircle2 } from 'lucide-react'
import { DocumentUpload } from '../../components/ocr/DocumentUpload'
import { OCRResultViewer } from '../../components/ocr/OCRResultViewer'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { StatusBadge } from '../../components/ui/StatusBadge'
import {
  getPatients,
  getHospitalPrescriptions,
  createPrescriptionJson,
  verifyPrescription,
} from '../../api/hospitalApi'
import type { OCRResult, PatientProfile, Prescription, PrescriptionMedicine } from '../../types'

export function PrescriptionUploadPage() {
  const [searchParams] = useSearchParams()
  const prePatientId = searchParams.get('patientId') ?? ''
  const preAppointmentId = searchParams.get('appointmentId') ?? ''

  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([])
  const [patientId, setPatientId] = useState(prePatientId)
  const [diagnosis, setDiagnosis] = useState('')
  const [notes, setNotes] = useState('')
  const [medicines, setMedicines] = useState<PrescriptionMedicine[]>([
    { medicine_name: '', dosage: '', frequency: 'twice daily', duration: '5 days', instructions: 'After meals' },
  ])
  const [ocrResult, setOcrResult] = useState<OCRResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [savedMsg, setSavedMsg] = useState<string | null>(null)
  const [saveError, setSaveError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      const [pts, rxs] = await Promise.all([getPatients(), getHospitalPrescriptions()])
      setPatients(pts)
      setPrescriptions(rxs)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleOcrResult = (res: OCRResult) => {
    setOcrResult(res)
    const extractedMeds = (res.structured_data?.medications as Array<Record<string, string>> | undefined) ?? []
    if (extractedMeds.length > 0) {
      setMedicines(
        extractedMeds.map((m) => ({
          medicine_name: m.name || m.medicine_name || '',
          dosage: m.dosage || '',
          frequency: m.frequency || 'once daily',
          duration: m.duration || '5 days',
          instructions: m.instructions || '',
        }))
      )
    }
  }

  const handleSave = async (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!patientId) {
      setSaveError('Please select a patient.')
      return
    }
    const validMeds = medicines.filter((m) => m.medicine_name.trim())
    if (validMeds.length === 0 && !ocrResult?.raw_text) {
      setSaveError('Add at least one medicine or upload a prescription image.')
      return
    }
    setSaving(true)
    setSaveError(null)
    setSavedMsg(null)
    try {
      await createPrescriptionJson({
        patient_id: patientId,
        appointment_id: preAppointmentId || undefined,
        diagnosis: diagnosis.trim() || undefined,
        notes: notes.trim() || undefined,
        raw_ocr_text: ocrResult?.raw_text,
        confidence_score: ocrResult?.confidence,
        file_path: ocrResult?.file_path,
        file_url: ocrResult?.file_url,
        file_name: ocrResult?.file_name,
        medicines: validMeds,
      })
      setSavedMsg('Prescription saved and medication reminders created for the patient.')
      setOcrResult(null)
      setDiagnosis('')
      setNotes('')
      setMedicines([{ medicine_name: '', dosage: '', frequency: 'twice daily', duration: '5 days', instructions: 'After meals' }])
      await load()
    } catch {
      setSaveError('Could not save prescription. Please verify patient care relationship.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div className="lg:col-span-6 space-y-5">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900">Create / Upload Prescription</h2>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Authorized Patient *</label>
            <select
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
            >
              <option value="">Select a patient…</option>
              {patients.map((p) => (
                <option key={p.user_id} value={p.user_id}>
                  {p.full_name} ({p.patient_number ?? p.user_id.slice(0, 6)})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Diagnosis</label>
              <input
                value={diagnosis}
                onChange={(e) => setDiagnosis(e.target.value)}
                placeholder="e.g. Acute Viral Fever"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Clinical Notes</label>
              <input
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Hydrate well, rest 3 days"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-xl"
              />
            </div>
          </div>

          <DocumentUpload onResult={handleOcrResult} label="Optional: Upload Prescription Scan / PDF for OCR" />

          {ocrResult && (
            <div className="border-t border-slate-100 pt-4">
              <OCRResultViewer result={ocrResult} onConfirm={() => {}} readOnly />
            </div>
          )}

          {/* Medicines Editor */}
          <div className="space-y-3 pt-2 border-t border-slate-100">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Medications</span>
              <button
                type="button"
                onClick={() =>
                  setMedicines((prev) => [
                    ...prev,
                    { medicine_name: '', dosage: '', frequency: 'once daily', duration: '5 days', instructions: '' },
                  ])
                }
                className="inline-flex items-center gap-1 text-xs font-semibold text-sky-600 hover:underline"
              >
                <Plus className="w-3.5 h-3.5" /> Add Medicine
              </button>
            </div>

            {medicines.map((med, idx) => (
              <div key={idx} className="p-3 bg-slate-50 rounded-xl space-y-2 border border-slate-200/70">
                <div className="flex gap-2">
                  <input
                    placeholder="Medicine name *"
                    value={med.medicine_name}
                    onChange={(e) =>
                      setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, medicine_name: e.target.value } : m)))
                    }
                    className="flex-1 px-2.5 py-1.5 text-sm bg-white border border-slate-200 rounded-lg"
                  />
                  <input
                    placeholder="Dosage (500mg)"
                    value={med.dosage ?? ''}
                    onChange={(e) =>
                      setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, dosage: e.target.value } : m)))
                    }
                    className="w-28 px-2.5 py-1.5 text-sm bg-white border border-slate-200 rounded-lg"
                  />
                  {medicines.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setMedicines((prev) => prev.filter((_, i) => i !== idx))}
                      className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    placeholder="Frequency"
                    value={med.frequency ?? ''}
                    onChange={(e) =>
                      setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, frequency: e.target.value } : m)))
                    }
                    className="px-2.5 py-1.5 text-xs bg-white border border-slate-200 rounded-lg"
                  />
                  <input
                    placeholder="Duration"
                    value={med.duration ?? ''}
                    onChange={(e) =>
                      setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, duration: e.target.value } : m)))
                    }
                    className="px-2.5 py-1.5 text-xs bg-white border border-slate-200 rounded-lg"
                  />
                  <input
                    placeholder="Instructions"
                    value={med.instructions ?? ''}
                    onChange={(e) =>
                      setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, instructions: e.target.value } : m)))
                    }
                    className="px-2.5 py-1.5 text-xs bg-white border border-slate-200 rounded-lg"
                  />
                </div>
              </div>
            ))}
          </div>

          {saveError && <p className="text-xs text-rose-600 font-medium">{saveError}</p>}
          {savedMsg && <p className="text-xs text-emerald-700 font-medium">{savedMsg}</p>}

          <button
            type="button"
            onClick={() => handleSave()}
            disabled={saving}
            className="w-full py-2.5 px-4 bg-gradient-to-r from-sky-600 to-teal-600 text-white text-sm font-semibold rounded-xl disabled:opacity-50"
          >
            {saving ? 'Saving Prescription…' : 'Save Prescription & Schedule Medications'}
          </button>
        </div>
      </div>

      {/* Recent Hospital Prescriptions */}
      <div className="lg:col-span-6">
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
          <div className="px-5 py-4 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900">Hospital Prescriptions ({prescriptions.length})</h3>
          </div>
          {prescriptions.length === 0 ? (
            <p className="p-6 text-sm text-slate-400">No prescriptions issued yet.</p>
          ) : (
            <div className="divide-y divide-slate-100 max-h-[680px] overflow-y-auto">
              {prescriptions.map((rx) => (
                <div key={rx.id} className="p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{rx.patient_name ?? 'Patient'}</p>
                      <p className="text-xs text-slate-500">
                        {rx.doctor_name ?? 'Doctor'} • {rx.diagnosis ?? 'Consultation'} •{' '}
                        {new Date(rx.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={rx.is_verified ? 'verified' : 'pending_verification'} />
                      {!rx.is_verified && (
                        <button
                          onClick={async () => {
                            const updated = await verifyPrescription(rx.id)
                            setPrescriptions((prev) => prev.map((x) => (x.id === rx.id ? updated : x)))
                          }}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 bg-teal-50 px-2 py-1 rounded-lg hover:bg-teal-100"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Verify
                        </button>
                      )}
                    </div>
                  </div>
                  {rx.medicines?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {rx.medicines.map((m, i) => (
                        <span key={i} className="px-2 py-0.5 bg-slate-100 text-slate-700 rounded-md text-xs">
                          {m.medicine_name} {m.dosage}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
