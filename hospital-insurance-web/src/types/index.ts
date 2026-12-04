export interface User {
  id: string
  email: string
  full_name: string
  role: 'hospital_staff' | 'insurance_staff' | 'patient'
  job_title?: string
  organization_id?: string
  organization_name?: string
  is_active: boolean
  created_at: string
}

export interface PatientProfile {
  id: string
  user_id: string
  full_name: string
  date_of_birth: string
  gender?: string
  blood_type?: string
  phone?: string
  address?: string
  emergency_contact_name?: string
  emergency_contact_phone?: string
  created_at: string
}

export interface Hospital {
  id: string
  name: string
  registration_number: string
  address?: string
  phone?: string
  created_at: string
}

export interface Doctor {
  id: string
  hospital_id: string
  full_name: string
  specialization?: string
  license_number?: string
  phone?: string
  email?: string
  is_available: boolean
  created_at: string
}

export interface Symptom {
  id: string
  patient_id: string
  description: string
  severity?: 'mild' | 'moderate' | 'severe'
  duration?: string
  reported_at: string
}

export interface SymptomAnalysis {
  id: string
  symptom_id: string
  possible_conditions: string[]
  urgency_level: string
  recommendations: string[]
  analyzed_at: string
}

export interface Appointment {
  id: string
  patient_id: string
  doctor_id: string
  hospital_id: string
  scheduled_at: string
  reason?: string
  status: 'pending' | 'confirmed' | 'completed' | 'cancelled'
  notes?: string
  patient_name?: string
  doctor_name?: string
  hospital_name?: string
  created_at: string
}

export interface OCRResult {
  id?: string
  document_id?: string
  raw_text: string
  confidence: number
  uncertain_fields: UncertainField[]
  processed_at?: string
}

export interface UncertainField {
  key: string
  value: string
  confidence: number
}

export interface Prescription {
  id: string
  patient_id: string
  appointment_id?: string
  doctor_id?: string
  document_url?: string
  ocr_text?: string
  medications: PrescriptionMedication[]
  status: 'pending_verification' | 'verified' | 'rejected'
  verified_by?: string
  verified_at?: string
  created_at: string
  patient_name?: string
  doctor_name?: string
}

export interface PrescriptionMedication {
  name: string
  dosage: string
  frequency: string
  duration?: string
  instructions?: string
}

export interface MedicationSchedule {
  id: string
  patient_id: string
  prescription_id?: string
  medication_name: string
  dosage: string
  frequency: string
  start_date: string
  end_date?: string
  is_active: boolean
  times_per_day?: number
  created_at: string
}

export interface InsuranceCompany {
  id: string
  name: string
  registration_number: string
  contact_email?: string
  contact_phone?: string
  created_at: string
}

export interface Policy {
  id: string
  patient_id: string
  insurance_company_id: string
  policy_number: string
  coverage_type: string
  coverage_amount?: number
  premium_amount?: number
  valid_from: string
  valid_until: string
  is_active: boolean
  patient_name?: string
  created_at: string
}

export interface Claim {
  id: string
  patient_id: string
  policy_id: string
  appointment_id?: string
  prescription_id?: string
  amount_claimed: number
  amount_approved?: number
  status: 'pending' | 'under_review' | 'approved' | 'rejected' | 'paid'
  rejection_reason?: string
  submitted_at: string
  reviewed_at?: string
  patient_name?: string
  policy_number?: string
  created_at: string
}

export interface ClaimDocument {
  id: string
  claim_id: string
  document_url: string
  document_type?: string
  file_name: string
  ocr_text?: string
  ocr_confidence?: number
  uploaded_at: string
}

export interface Notification {
  id: string
  user_id: string
  title: string
  message: string
  type: string
  is_read: boolean
  related_entity_type?: string
  related_entity_id?: string
  created_at: string
}

export interface JourneyState {
  id: string
  patient_id: string
  current_phase: string
  phase_history: PhaseHistoryEntry[]
  metadata?: Record<string, unknown>
  updated_at: string
}

export interface PhaseHistoryEntry {
  phase: string
  entered_at: string
  notes?: string
}

export interface DashboardStats {
  today_appointments: number
  active_patients: number
  pending_prescriptions: number
  doctors_available: number
}

export interface InsuranceDashboardStats {
  total_claims: number
  pending_review: number
  approved_this_month: number
  rejected_this_month: number
}

export interface WeeklyAppointmentData {
  day: string
  count: number
}

export interface ClaimStatusDistribution {
  status: string
  count: number
}
