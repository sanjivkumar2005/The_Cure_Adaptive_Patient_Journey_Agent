import axiosClient from './axiosClient'
import type { OCRResult } from '../types'

/** Raw shape returned by the backend OCR endpoint (app/schemas/prescription.py OCRResultOut) */
interface BackendOCRResult {
  raw_text: string
  structured_data?: Record<string, unknown>
  confidence_score: number
  uncertain_fields: { key: string; value: string; confidence: number }[]
  words?: { text: string; confidence: number }[]
  page_number?: number
  overall_confidence?: number
}

/** Map backend OCR response to the web-app OCRResult type */
function mapOCRResult(raw: BackendOCRResult): OCRResult {
  return {
    raw_text: raw.raw_text,
    confidence: Math.round(raw.confidence_score),
    uncertain_fields: raw.uncertain_fields.map((f) => ({
      key: f.key,
      value: f.value,
      confidence: f.confidence,
    })),
  }
}

export async function uploadDocument(file: File): Promise<OCRResult> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await axiosClient.post<BackendOCRResult>('/api/ocr/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return mapOCRResult(res.data)
}
