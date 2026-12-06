import axiosClient from './axiosClient'
import type { OCRResult } from '../types'

interface BackendOCRResult {
  raw_text: string
  structured_data?: Record<string, unknown>
  confidence_score: number
  uncertain_fields: { key: string; value: string; confidence: number }[]
  file_path?: string
  file_url?: string
  file_name?: string
}

function mapOCRResult(raw: BackendOCRResult): OCRResult {
  return {
    raw_text: raw.raw_text,
    confidence: Math.round(raw.confidence_score),
    uncertain_fields: (raw.uncertain_fields ?? []).map((f) => ({
      key: f.key,
      value: f.value,
      confidence: f.confidence,
    })),
    structured_data: raw.structured_data,
    file_path: raw.file_path,
    file_url: raw.file_url,
    file_name: raw.file_name,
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
