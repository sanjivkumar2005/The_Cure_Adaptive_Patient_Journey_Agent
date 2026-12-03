import axiosClient from './axiosClient'
import type { OCRResult } from '../types'

/** Raw shape returned by the backend OCR endpoint */
interface BackendOCRResult {
  raw_text: string
  words: { text: string; confidence: number }[]
  uncertain_fields: string[]  // array of uncertain word strings
  page_number: number
  overall_confidence: number
}

/** Map backend OCR response to the web-app OCRResult type */
function mapOCRResult(raw: BackendOCRResult): OCRResult {
  return {
    raw_text: raw.raw_text,
    confidence: Math.round(raw.overall_confidence),
    uncertain_fields: raw.uncertain_fields.map((text, index) => ({
      key: `field_${index + 1}`,
      value: text,
      confidence: 0,  // individual word confidence not surfaced here; treat as low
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
