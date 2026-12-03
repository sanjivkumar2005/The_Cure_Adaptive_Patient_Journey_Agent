import { Navigate } from 'react-router-dom'
import useAuthStore from '../../store/authStore'

interface ProtectedRouteProps {
  requiredRole: string
  children: React.ReactNode
}

export function ProtectedRoute({ requiredRole, children }: ProtectedRouteProps) {
  const { isAuthenticated, user } = useAuthStore()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (user?.role !== requiredRole) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}
