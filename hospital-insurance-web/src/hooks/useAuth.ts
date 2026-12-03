import useAuthStore from '../store/authStore'

export function useAuth() {
  const store = useAuthStore()

  const isHospitalUser = () => store.user?.role === 'hospital_staff'
  const isInsuranceUser = () => store.user?.role === 'insurance_staff'

  return {
    ...store,
    isHospitalUser,
    isInsuranceUser,
  }
}
