export interface User {
  id: string
  email: string
  full_name?: string
  role: 'hospital_staff' | 'insurance_staff' | 'patient' | 'doctor' | 'admin'
  job_title?: string
  organization_id?: string
  organization_name?: string
  is_active?: boolean
  created_at?: string
}

export interface PatientProfile {
  id: string
  user_id: string
  patient_number?: string
  full_name: string
  date_of_birth?: string
  gender?: string
  blood_type?: string
  phone?: string
  address?: string
  emergency_contact_name?: string
  emergency_contact_phone?: string
  medical_history?: string
  allergies?: string[]
  current_medications?: string[]
  preferred_language?: string
  created_at?: string
}

export interface Hospital {
  id: string
  name: string
  registration_number?: string
  address?: string
  city?: string
  phone?: string
  email?: string
  description?: string
  departments: string[]
  facilities: string[]
  operating_hours: Record<string, string>
  logo_url?: string
  is_active: boolean
  active_doctors_count: number
  total_doctors_count: number
}

export interface DoctorAvailabilitySlot {
  id?: string
  doctor_id?: string
  day_of_week: number
  start_time: string
  end_time: string
  slot_duration_minutes: number
  is_active: boolean
}

export interface Doctor {
  id: string
  user_id: string
  hospital_id?: string
  hospital_name?: string
  hospital_city?: string
  full_name: string
  specialisation?: string
  department?: string
  license_number?: string
  qualification?: string
  experience_years: number
  consultation_fee?: number
  phone?: string
  email?: string
  bio?: string
  avatar_url?: string
  availability_schedule?: Record<string, unknown>
  is_available: boolean
  is_active: boolean
  created_at?: string
}

export interface Appointment {
  id: string
  patient_id: string
  doctor_id?: string
  hospital_id?: string
  scheduled_at: string
  reason?: string
  status: 'pending' | 'confirmed' | 'rejected' | 'completed' | 'cancelled' | 'rescheduled'
  notes?: string
  rejection_reason?: string
  consultation_summary?: string
  appointment_type?: string
  patient_name?: string
  patient_number?: string
  doctor_name?: string
  doctor_specialisation?: string
  hospital_name?: string
  created_at: string
}

export interface OCRResult {
  id?: string
  document_id?: string
  raw_text: string
  confidence: number
  uncertain_fields: UncertainField[]
  structured_data?: Record<string, unknown>
  file_path?: string
  file_url?: string
  file_name?: string
}

export interface UncertainField {
  key: string
  value: string
  confidence: number
}

export interface PrescriptionMedicine {
  medicine_name: string
  dosage?: string
  frequency?: string
  duration?: string
  instructions?: string
}

export interface Prescription {
  id: string
  patient_id: string
  appointment_id?: string
  doctor_id?: string
  hospital_id?: string
  prescription_date?: string
  diagnosis?: string
  notes?: string
  raw_ocr_text?: string
  structured_data?: Record<string, unknown>
  confidence_score?: number
  is_verified: boolean
  verified_at?: string
  file_path?: string
  file_url?: string
  file_name?: string
  medicines: PrescriptionMedicine[]
  created_at: string
  patient_name?: string
  doctor_name?: string
  hospital_name?: string
}

export interface Policy {
  id: string
  patient_id: string
  company_id: string
  policy_number: string
  coverage_type?: string
  coverage_amount?: number
  premium_amount?: number
  deductible_amount?: number
  valid_from?: string
  valid_until?: string
  is_active: boolean
  patient_name?: string
  patient_number?: string
  company_name?: string
}

export interface ClaimPrediction {
  id: string
  claim_id: string
  predicted_outcome: 'eligible' | 'ineligible' | 'manual_review' | string
  is_eligible: boolean
  confidence?: number | null
  risk_level: 'low' | 'medium' | 'high' | string
  risk_indicators: string[]
  contributing_factors: Array<{ factor: string; impact: string; detail: string }>
  recommended_amount?: number | null
  model_name?: string
  created_at: string
}

export interface ClaimAuditLog {
  id: string
  claim_id: string
  actor_id?: string
  actor_role?: string
  action: string
  previous_status?: string
  new_status?: string
  comments?: string
  created_at: string
}

export interface Claim {
  id: string
  patient_id: string
  hospital_id?: string
  policy_id?: string
  company_id: string
  appointment_id?: string
  prescription_id?: string
  claim_number?: string
  amount_claimed: number
  amount_approved?: number
  treatment_details?: string
  predicted_status?: string
  approval_probability?: number
  status: string
  rejection_reason?: string
  review_comments?: string
  submitted_at: string
  resolved_at?: string
  patient_name?: string
  patient_number?: string
  hospital_name?: string
  company_name?: string
  policy_number?: string
  latest_prediction?: ClaimPrediction | null
}

export interface ClaimDocument {
  id: string
  claim_id: string
  file_path: string
  file_type?: string
  file_name?: string
  file_url?: string
  ocr_text?: string
  ocr_confidence?: number
  uploaded_at: string
}

export interface Notification {
  id: string
  user_id: string
  title: string
  message: string
  type?: string
  is_read: boolean
  related_entity_type?: string
  related_entity_id?: string
  created_at: string
}

export interface DashboardStats {
  total_patients: number
  total_doctors: number
  active_doctors: number
  doctors_available: number
  active_patients: number
  today_appointments: number
  pending_appointments: number
  completed_appointments: number
  pending_prescriptions: number
  pending_insurance_claims: number
  total_insurance_claims: number
}

export interface InsuranceDashboardStats {
  total_claims: number
  pending_review: number
  approved_this_month: number
  rejected_this_month: number
  approved_total: number
  rejected_total: number
  additional_info_requested: number
  total_requested_amount: number
  total_approved_amount: number
}

export interface WeeklyAppointmentData {
  day: string
  count: number
}

export interface MonthlyTrendData {
  month: string
  appointments: number
  patients: number
}

export interface MonthlyClaimOverview {
  month: string
  claims: number
  requested_amount: number
  approved_amount: number
}

export interface ClaimStatusDistribution {
  status: string
  count: number
}

export interface InsuranceCompanyOption {
  id: string
  name: string
  contact_email?: string
  contact_phone?: string
}
