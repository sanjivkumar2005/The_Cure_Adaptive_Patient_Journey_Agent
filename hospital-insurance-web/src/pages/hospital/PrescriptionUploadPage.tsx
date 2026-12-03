import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { DocumentUpload } from '../../components/ocr/DocumentUpload'
import { OCRResultViewer } from '../../components/ocr/OCRResultViewer'
import { LoadingSpinner } from '../../components/ui/LoadingSpinner'
import { getPatients, createPrescription } from '../../api/hospitalApi'
import type { OCRResult, PatientProfile } from '../../types'

export function PrescriptionUploadPage() {
  const [searchParams] = useSearchParams()
  const prePatientId = searchParams.get('patientId') ?? ''

  const [patients, setPatients] = useState<PatientProfile[]>([])
  const [patientId, setPatientId] = useState(prePatientId)
  const [ocrResult, setOcrResult] = useState<OCRResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [saved, setSaved] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  useEffect(() => {
    getPatients()
      .then(setPatients)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleConfirm = async (correctedFields: Record<string, string>) => {
    if (!ocrResult) return
    setSaveError(null)
    try {
      const form = new FormData()
      form.append('patient_id', patientId)
      form.append('ocr_text', ocrResult.raw_text)
      form.append('corrected_fields', JSON.stringify(correctedFields))
      await createPrescription(form)
      setSaved(true)
    } catch {
      setSaveError('Could not save prescription. Please try again.')
    }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div className="max-w-xl space-y-5">
      {saved ? (
        <div className="bg-green-50 border border-green-200 rounded-xl p-5">
          <p className="text-sm font-medium text-green-800">Prescription saved successfully.</p>
        </div>
      ) : (
        <>
          {/* Patient selector */}
          <div className="bg-white border border-gray-200 rounded-xl p-5">
            <label className="block text-sm font-medium text-gray-700 mb-1">Patient</label>
            <select
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-400"
            >
              <option value="">Select a patient</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>{p.full_name}</option>
              ))}
            </select>
          </div>

          {/* Upload */}
          <div className="bg-white border border-gray-200 rounded-xl p-5">
            <DocumentUpload
              onResult={setOcrResult}
              label="Upload prescription image or PDF"
            />
          </div>

          {/* OCR result */}
          {ocrResult && (
            <div className="bg-white border border-gray-200 rounded-xl p-5">
              <h3 className="text-sm font-semibold text-gray-900 mb-4">Extracted prescription text</h3>
              <OCRResultViewer result={ocrResult} onConfirm={handleConfirm} />
            </div>
          )}

          {saveError && <p className="text-sm text-red-600">{saveError}</p>}
        </>
      )}
    </div>
  )
}
