import axiosClient from './axiosClient'
import type {
  Appointment,
  Claim,
  DashboardStats,
  Doctor,
  DoctorAvailabilitySlot,
  Hospital,
  InsuranceCompanyOption,
  MonthlyTrendData,
  PatientProfile,
  Policy,
  Prescription,
  PrescriptionMedicine,
  WeeklyAppointmentData,
} from '../types'

export async function getDashboardStats(): Promise<DashboardStats> {
  const res = await axiosClient.get<DashboardStats>('/api/hospital/dashboard/stats')
  return res.data
}

export async function getWeeklyAppointments(): Promise<WeeklyAppointmentData[]> {
  const res = await axiosClient.get<WeeklyAppointmentData[]>('/api/hospital/dashboard/weekly-appointments')
  return res.data
}

export async function getMonthlyTrends(): Promise<MonthlyTrendData[]> {
  const res = await axiosClient.get<MonthlyTrendData[]>('/api/hospital/dashboard/monthly-trends')
  return res.data
}

export async function getHospitalProfile(): Promise<Hospital> {
  const res = await axiosClient.get<Hospital>('/api/hospital/profile')
  return res.data
}

export async function updateHospitalProfile(data: Partial<Hospital>): Promise<Hospital> {
  const res = await axiosClient.put<Hospital>('/api/hospital/profile', data)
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

export async function getPatientFullProfile(id: string): Promise<{
  profile: PatientProfile
  active_insurance: Policy[]
}> {
  const res = await axiosClient.get(`/api/patients/${id}/full`)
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

export async function updateAppointmentStatus(
  id: string,
  status: string,
  notes?: string,
  rejectionReason?: string,
  consultationSummary?: string
): Promise<Appointment> {
  const res = await axiosClient.put<Appointment>(`/api/appointments/${id}/status`, {
    status,
    notes,
    rejection_reason: rejectionReason,
    consultation_summary: consultationSummary,
  })
  return res.data
}

// ── Doctor Management ────────────────────────────────────────────────────────

export async function getDoctors(params?: { search?: string; specialisation?: string }): Promise<Doctor[]> {
  const res = await axiosClient.get<Doctor[]>('/api/hospital/doctors', { params })
  return res.data
}

export async function createDoctor(data: {
  email: string
  password: string
  full_name: string
  specialisation: string
  department?: string
  license_number?: string
  qualification?: string
  experience_years?: number
  consultation_fee?: number
  phone?: string
  bio?: string
  is_active?: boolean
  is_available?: boolean
}): Promise<Doctor> {
  const res = await axiosClient.post<Doctor>('/api/doctors', data)
  return res.data
}

export async function updateDoctor(doctorId: string, data: Partial<Doctor>): Promise<Doctor> {
  const res = await axiosClient.put<Doctor>(`/api/doctors/${doctorId}`, data)
  return res.data
}

export async function toggleDoctorStatus(doctorId: string, isActive: boolean): Promise<Doctor> {
  const res = await axiosClient.patch<Doctor>(`/api/doctors/${doctorId}/status`, { is_active: isActive })
  return res.data
}

export async function archiveDoctor(doctorId: string): Promise<Doctor> {
  const res = await axiosClient.delete<Doctor>(`/api/doctors/${doctorId}`)
  return res.data
}

export async function getDoctorAvailability(doctorId: string): Promise<DoctorAvailabilitySlot[]> {
  const res = await axiosClient.get<DoctorAvailabilitySlot[]>(`/api/doctors/${doctorId}/availability`)
  return res.data
}

export async function updateDoctorAvailability(
  doctorId: string,
  slots: DoctorAvailabilitySlot[]
): Promise<DoctorAvailabilitySlot[]> {
  const res = await axiosClient.put<DoctorAvailabilitySlot[]>(`/api/doctors/${doctorId}/availability`, slots)
  return res.data
}

// ── Prescriptions ────────────────────────────────────────────────────────────

export async function getPatientAppointments(patientId: string): Promise<Appointment[]> {
  const res = await axiosClient.get<Appointment[]>('/api/appointments', { params: { patient_id: patientId } })
  return res.data
}

export async function getPatientPrescriptions(patientId: string): Promise<Prescription[]> {
  const res = await axiosClient.get<Prescription[]>(`/api/prescriptions/patient/${patientId}`)
  return res.data
}

export async function getHospitalPrescriptions(): Promise<Prescription[]> {
  const res = await axiosClient.get<Prescription[]>('/api/prescriptions/hospital')
  return res.data
}

export async function createPrescriptionJson(data: {
  patient_id: string
  appointment_id?: string
  diagnosis?: string
  notes?: string
  raw_ocr_text?: string
  structured_data?: Record<string, unknown>
  confidence_score?: number
  file_path?: string
  file_url?: string
  file_name?: string
  medicines: PrescriptionMedicine[]
}): Promise<Prescription> {
  const res = await axiosClient.post<Prescription>('/api/prescriptions', data)
  return res.data
}

export async function createPrescription(data: FormData): Promise<Prescription> {
  const res = await axiosClient.post<Prescription>('/api/prescriptions', data, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function verifyPrescription(prescriptionId: string): Promise<Prescription> {
  const res = await axiosClient.put<Prescription>(`/api/prescriptions/${prescriptionId}/verify`)
  return res.data
}

// ── Hospital Insurance ───────────────────────────────────────────────────────

export async function getHospitalClaims(): Promise<Claim[]> {
  const res = await axiosClient.get<Claim[]>('/api/hospital/claims')
  return res.data
}

export async function createHospitalClaim(data: {
  patient_id: string
  policy_id?: string
  company_id?: string
  appointment_id?: string
  amount_claimed: number
  treatment_details: string
}): Promise<Claim> {
  const res = await axiosClient.post<Claim>('/api/hospital/claims', data)
  return res.data
}

export async function getHospitalPatientPolicies(patientId: string): Promise<Policy[]> {
  const res = await axiosClient.get<Policy[]>(`/api/hospital/patients/${patientId}/policies`)
  return res.data
}

export async function getInsuranceCompanies(): Promise<InsuranceCompanyOption[]> {
  const res = await axiosClient.get<InsuranceCompanyOption[]>('/api/insurance/companies')
  return res.data
}

export async function uploadHospitalClaimDoc(claimId: string, file: File): Promise<void> {
  const form = new FormData()
  form.append('file', file)
  await axiosClient.post(`/api/insurance/claims/${claimId}/documents`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
