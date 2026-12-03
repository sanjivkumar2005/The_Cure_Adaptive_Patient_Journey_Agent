import axiosClient from './axiosClient'
import type {
  DashboardStats,
  WeeklyAppointmentData,
  PatientProfile,
  Appointment,
  Doctor,
  Prescription,
} from '../types'

export async function getDashboardStats(): Promise<DashboardStats> {
  const res = await axiosClient.get<DashboardStats>('/api/hospital/dashboard/stats')
  return res.data
}

export async function getWeeklyAppointments(): Promise<WeeklyAppointmentData[]> {
  const res = await axiosClient.get<WeeklyAppointmentData[]>('/api/hospital/dashboard/weekly-appointments')
  return res.data
}

export async function getPatients(search?: string): Promise<PatientProfile[]> {
  const res = await axiosClient.get<PatientProfile[]>('/api/patients', {
    params: search ? { search } : {},
  })
  return res.data
}

export async function getPatientById(id: string): Promise<PatientProfile> {
  const res = await axiosClient.get<PatientProfile>(`/api/patients/${id}`)
  return res.data
}

export async function getPatientFullProfile(id: string): Promise<PatientProfile> {
  const res = await axiosClient.get<PatientProfile>(`/api/patients/${id}/full`)
  return res.data
}

export async function getAppointments(filters?: Record<string, string>): Promise<Appointment[]> {
  const res = await axiosClient.get<Appointment[]>('/api/appointments', { params: filters ?? {} })
  return res.data
}

export async function getAppointmentById(id: string): Promise<Appointment> {
  const res = await axiosClient.get<Appointment>(`/api/appointments/${id}`)
  return res.data
}

export async function updateAppointmentStatus(id: string, status: string, notes?: string): Promise<Appointment> {
  const res = await axiosClient.put<Appointment>(`/api/appointments/${id}/status`, { status, notes })
  return res.data
}

export async function getDoctors(): Promise<Doctor[]> {
  const res = await axiosClient.get<Doctor[]>('/api/doctors')
  return res.data
}

export async function getPatientAppointments(patientId: string): Promise<Appointment[]> {
  const res = await axiosClient.get<Appointment[]>('/api/appointments', { params: { patient_id: patientId } })
  return res.data
}

export async function getPatientPrescriptions(patientId: string): Promise<Prescription[]> {
  const res = await axiosClient.get<Prescription[]>('/api/prescriptions', { params: { patient_id: patientId } })
  return res.data
}

export async function createPrescription(data: FormData): Promise<Prescription> {
  const res = await axiosClient.post<Prescription>('/api/prescriptions', data, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}
