import { useState, useRef } from 'react'
import { Upload, FileText, AlertCircle } from 'lucide-react'
import { uploadDocument } from '../../api/ocrApi'
import type { OCRResult } from '../../types'
import { LoadingSpinner } from '../ui/LoadingSpinner'

interface DocumentUploadProps {
  onResult: (result: OCRResult) => void
  label?: string
}

const ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg', 'pdf']
const MAX_SIZE_BYTES = 10 * 1024 * 1024 // 10 MB

export function DocumentUpload({ onResult, label = 'Upload document' }: DocumentUploadProps) {
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)
  const [isDragOver, setIsDragOver] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const validate = (f: File): string | null => {
    const ext = f.name.split('.').pop()?.toLowerCase() ?? ''
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      return `Unsupported file type. Allowed: ${ALLOWED_EXTENSIONS.join(', ')}`
    }
    if (f.size > MAX_SIZE_BYTES) {
      return `File too large. Maximum size is 10 MB.`
    }
    return null
  }

  const handleFile = (f: File) => {
    const err = validate(f)
    if (err) {
      setError(err)
      setFile(null)
    } else {
      setError(null)
      setFile(f)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped) handleFile(dropped)
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0]
    if (selected) handleFile(selected)
  }

  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    setError(null)
    try {
      const result = await uploadDocument(file)
      onResult(result)
    } catch {
      setError('Could not process the document. Please try again.')
    } finally {
      setUploading(false)
    }
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <div className="space-y-3">
      <label className="block text-sm font-medium text-gray-700">{label}</label>

      <div
        className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors ${
          isDragOver ? 'border-sky-400 bg-sky-50' : 'border-gray-300 hover:border-sky-400 hover:bg-sky-50/40'
        }`}
        onDragOver={(e) => { e.preventDefault(); setIsDragOver(true) }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
      >
        <Upload className="w-8 h-8 text-gray-400 mx-auto mb-2" />
        <p className="text-sm text-gray-600">
          Drag and drop a file, or{' '}
          <span className="text-sky-600 font-medium">browse</span>
        </p>
        <p className="text-xs text-gray-400 mt-1">PNG, JPG, JPEG, PDF — max 10 MB</p>
        <input
          ref={inputRef}
          type="file"
          accept=".png,.jpg,.jpeg,.pdf"
          className="hidden"
          onChange={handleInputChange}
        />
      </div>

      {file && (
        <div className="flex items-center gap-3 px-3 py-2 bg-gray-50 border border-gray-200 rounded-lg">
          <FileText className="w-4 h-4 text-gray-500 shrink-0" />
          <span className="text-sm text-gray-700 truncate flex-1">{file.name}</span>
          <span className="text-xs text-gray-400 shrink-0">{formatSize(file.size)}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 text-sm text-red-600">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {uploading ? (
        <LoadingSpinner />
      ) : (
        <button
          onClick={handleUpload}
          disabled={!file}
          className="w-full py-2 px-4 bg-sky-500 hover:bg-sky-600 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
        >
          Upload and Extract Text
        </button>
      )}
    </div>
  )
}
