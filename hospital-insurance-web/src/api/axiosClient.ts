import axios from 'axios'

const axiosClient = axios.create({
  baseURL: (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000',
  timeout: 20000,
})

axiosClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

axiosClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !String(error.config?.url ?? '').includes('/api/auth/login')) {
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export function extractErrorMessage(err: unknown, fallback = 'An unexpected error occurred.'): string {
  const ax = err as { response?: { data?: { detail?: unknown; error?: string }; status?: number }; code?: string; message?: string }
  if (ax?.code === 'ERR_NETWORK' || ax?.message === 'Network Error') {
    return 'Unable to connect to the server. Please verify the backend service is running.'
  }
  const detail = ax?.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string }
    if (first?.msg) return first.msg
  }
  return fallback
}

export default axiosClient
