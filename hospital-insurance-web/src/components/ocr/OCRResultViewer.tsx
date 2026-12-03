import { useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import type { OCRResult, UncertainField } from '../../types'

interface OCRResultViewerProps {
  result: OCRResult
  onConfirm: (correctedFields: Record<string, string>) => void
  readOnly?: boolean
}

export function OCRResultViewer({ result, onConfirm, readOnly = false }: OCRResultViewerProps) {
  const [fields, setFields] = useState<Record<string, string>>(
    Object.fromEntries((result.uncertain_fields ?? []).map((f: UncertainField) => [f.key, f.value]))
  )
  const [touched, setTouched] = useState<Set<string>>(new Set())

  const confidence = result.confidence ?? 0
  const uncertainFields = result.uncertain_fields ?? []
  const allUncertainTouched = uncertainFields.every((f) => touched.has(f.key))

  const confidenceColor =
    confidence >= 80 ? 'bg-green-500' : confidence >= 50 ? 'bg-amber-400' : 'bg-red-500'

  const confidenceLabel =
    confidence >= 80 ? 'High confidence' : confidence >= 50 ? 'Moderate confidence' : 'Low confidence — review carefully'

  const handleFieldChange = (key: string, value: string) => {
    setFields((prev) => ({ ...prev, [key]: value }))
    setTouched((prev) => new Set([...prev, key]))
  }

  return (
    <div className="space-y-4">
      {/* Confidence */}
      <div>
        <div className="flex items-center justify-between mb-1">
          <span className="text-xs font-medium text-gray-600">OCR Confidence</span>
          <span className="text-xs text-gray-500">{confidence}% — {confidenceLabel}</span>
        </div>
        <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all ${confidenceColor}`}
            style={{ width: `${confidence}%` }}
          />
        </div>
      </div>

      {/* Raw text */}
      <div>
        <label className="block text-xs font-medium text-gray-600 mb-1">Extracted text</label>
        <textarea
          readOnly
          value={result.raw_text}
          rows={8}
          className="w-full text-sm text-gray-700 bg-gray-50 border border-gray-200 rounded-lg p-3 resize-none font-mono"
        />
      </div>

      {/* Uncertain fields */}
      {uncertainFields.length > 0 && !readOnly && (
        <div>
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            <span className="text-xs font-semibold text-amber-700">Review required — these fields need confirmation</span>
          </div>
          <div className="space-y-2">
            {uncertainFields.map((f) => (
              <div key={f.key}>
                <label className="block text-xs font-medium text-gray-600 mb-0.5">
                  {f.key}{' '}
                  <span className="text-amber-600 font-normal">({f.confidence}% confident)</span>
                </label>
                <input
                  type="text"
                  value={fields[f.key] ?? ''}
                  onChange={(e) => handleFieldChange(f.key, e.target.value)}
                  className={`w-full text-sm px-3 py-2 rounded-lg border focus:outline-none focus:ring-2 focus:ring-amber-400/40 ${
                    touched.has(f.key)
                      ? 'border-gray-300 bg-white'
                      : 'border-amber-400 bg-amber-50'
                  }`}
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {!readOnly && (
        <button
          onClick={() => onConfirm(fields)}
          disabled={!allUncertainTouched && uncertainFields.length > 0}
          className="w-full py-2 px-4 bg-sky-500 hover:bg-sky-600 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
        >
          {uncertainFields.length > 0 && !allUncertainTouched
            ? 'Review all highlighted fields to continue'
            : 'Confirm and Save'}
        </button>
      )}
    </div>
  )
}
