import axiosClient from './axiosClient'
import type { User } from '../types'

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  role: string
  user_id: string
  user: User
}

export interface RegisterRequest {
  role: 'hospital_staff' | 'insurance_staff'
  full_name: string
  email: string
  password: string
  job_title?: string
  organization_name: string
  registration_number: string
  address?: string
  city?: string
  phone?: string
  contact_email?: string
  contact_phone?: string
}

export async function login(data: LoginRequest): Promise<LoginResponse> {
  const res = await axiosClient.post<LoginResponse>('/api/auth/login', data)
  return res.data
}

export async function register(data: RegisterRequest): Promise<LoginResponse> {
  const res = await axiosClient.post<LoginResponse>('/api/auth/register', data)
  return res.data
}

export async function forgotPassword(email: string, newPassword?: string): Promise<{ message: string }> {
  const res = await axiosClient.post<{ message: string }>('/api/auth/forgot-password', {
    email,
    new_password: newPassword,
  })
  return res.data
}
