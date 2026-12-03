import axiosClient from './axiosClient'
import type { OCRResult } from '../types'

export async function uploadDocument(file: File): Promise<OCRResult> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await axiosClient.post<OCRResult>('/api/ocr/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}
