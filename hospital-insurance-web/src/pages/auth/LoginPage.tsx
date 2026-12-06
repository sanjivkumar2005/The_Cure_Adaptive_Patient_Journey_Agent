import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, HeartPulse, ShieldCheck, Building2, Activity, Lock, Mail } from 'lucide-react'
import { login, forgotPassword } from '../../api/authApi'
import useAuthStore from '../../store/authStore'

export function LoginPage() {
  const navigate = useNavigate()
  const authLogin = useAuthStore((s) => s.login)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  // Forgot password modal state
  const [resetOpen, setResetOpen] = useState(false)
  const [resetEmail, setResetEmail] = useState('')
  const [resetNewPw, setResetNewPw] = useState('')
  const [resetMsg, setResetMsg] = useState<string | null>(null)
  const [resetErr, setResetErr] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await login({ email: email.trim(), password })
      authLogin(res.access_token, res.user)
      if (res.user.role === 'hospital_staff' || res.user.role === 'doctor') {
        navigate('/hospital/dashboard')
      } else if (res.user.role === 'insurance_staff') {
        navigate('/insurance/dashboard')
      } else {
        setError('This web portal is for Hospital and Insurance staff. Patients should use the THE CURE mobile app.')
        useAuthStore.getState().logout()
      }
    } catch (err: unknown) {
      const axiosErr = err as { response?: { status?: number; data?: { detail?: string } }; code?: string }
      const status = axiosErr?.response?.status
      if (!axiosErr?.response) {
        setError('Unable to connect to the server. Please verify the backend API is running.')
      } else if (status === 401 || status === 400) {
        setError(axiosErr.response.data?.detail || 'Invalid login credentials.')
      } else if (status === 403) {
        setError(axiosErr.response.data?.detail || 'Account is deactivated.')
      } else {
        setError(axiosErr.response.data?.detail || 'Could not sign in. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setResetErr(null)
    setResetMsg(null)
    try {
      const res = await forgotPassword(resetEmail.trim(), resetNewPw || undefined)
      setResetMsg(res.message)
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setResetErr(detail ?? 'Could not reset password.')
    }
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Left Brand Hero */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-slate-900 via-sky-900 to-teal-800 text-white p-12 flex-col justify-between relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 bg-sky-500/20 rounded-full blur-3xl" />
        <div className="absolute -left-24 -bottom-24 w-96 h-96 bg-teal-400/20 rounded-full blur-3xl" />

        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-white/15 backdrop-blur flex items-center justify-center border border-white/20">
              <HeartPulse className="w-6 h-6 text-teal-300" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-wide">THE CURE</h1>
              <p className="text-xs text-sky-200">Autonomous Patient Journey Agent (APJA)</p>
            </div>
          </div>
        </div>

        <div className="relative z-10 space-y-6 max-w-lg">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/20 text-xs font-medium text-teal-200">
            <Activity className="w-3.5 h-3.5" /> Connected Healthcare Command Center
          </span>
          <h2 className="text-4xl font-bold leading-tight">
            Unified clinical &amp; insurance operations in real time.
          </h2>
          <p className="text-sky-100/90 text-sm leading-relaxed">
            Coordinate patient appointments, doctor availability, digital prescriptions, and AI-assisted
            insurance claim reviews across one synchronized Supabase-backed platform.
          </p>

          <div className="grid grid-cols-2 gap-4 pt-4">
            <div className="p-4 rounded-2xl bg-white/10 border border-white/15 backdrop-blur-sm">
              <Building2 className="w-5 h-5 text-sky-300 mb-2" />
              <p className="text-sm font-semibold">Hospital Portal</p>
              <p className="text-xs text-sky-100/80 mt-1">Manage doctors, appointments, prescriptions &amp; claims.</p>
            </div>
            <div className="p-4 rounded-2xl bg-white/10 border border-white/15 backdrop-blur-sm">
              <ShieldCheck className="w-5 h-5 text-teal-300 mb-2" />
              <p className="text-sm font-semibold">Insurance Portal</p>
              <p className="text-xs text-sky-100/80 mt-1">AI-assisted claim assessment, risk flags &amp; audit trail.</p>
            </div>
          </div>
        </div>

        <p className="relative z-10 text-xs text-sky-200/70">
          THE CURE Healthcare Platform • Role-Based Access &amp; Supabase RLS Secured
        </p>
      </div>

      {/* Right Login Card */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden text-center">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-sky-600 to-teal-600 text-white mb-3 shadow-md">
              <HeartPulse className="w-6 h-6" />
            </div>
            <h1 className="text-2xl font-bold text-slate-900">THE CURE</h1>
            <p className="text-sm text-slate-500">Hospital &amp; Insurance Portal</p>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-7 shadow-sm">
            <div className="mb-6">
              <h2 className="text-xl font-bold text-slate-900">Sign in to your portal</h2>
              <p className="text-sm text-slate-500 mt-1">
                Hospital and insurance staff are automatically routed to their workspace.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Email address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-10 pr-3.5 py-2.5 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-500"
                    placeholder="staff@hospital.dev"
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-sm font-medium text-slate-700">Password</label>
                  <button
                    type="button"
                    onClick={() => {
                      setResetEmail(email)
                      setResetOpen(true)
                    }}
                    className="text-xs text-sky-600 hover:underline font-medium"
                  >
                    Forgot password?
                  </button>
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-10 pr-10 py-2.5 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-500"
                    placeholder="••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {error && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 px-4 bg-gradient-to-r from-sky-600 to-teal-600 hover:from-sky-700 hover:to-teal-700 disabled:opacity-50 text-white text-sm font-semibold rounded-xl shadow-sm transition-all"
              >
                {loading ? 'Signing in…' : 'Sign In'}
              </button>
            </form>

            {/* Quick demo presets for presentation */}
            <div className="mt-5 pt-5 border-t border-slate-100">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Demo Portal Accounts
              </p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setEmail('eastcoast@thecure.dev')
                    setPassword('EastCoast@2024')
                  }}
                  className="text-left p-2 rounded-lg border border-slate-200 hover:border-sky-300 hover:bg-sky-50/50 transition-colors"
                >
                  <span className="block text-xs font-semibold text-slate-700">Hospital Admin</span>
                  <span className="block text-[11px] text-slate-500 truncate">eastcoast@thecure.dev</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEmail('lifeshield@thecure.dev')
                    setPassword('LifeShield@2024')
                  }}
                  className="text-left p-2 rounded-lg border border-slate-200 hover:border-teal-300 hover:bg-teal-50/50 transition-colors"
                >
                  <span className="block text-xs font-semibold text-slate-700">Insurance Reviewer</span>
                  <span className="block text-[11px] text-slate-500 truncate">lifeshield@thecure.dev</span>
                </button>
              </div>
            </div>

            <p className="mt-5 text-center text-sm text-slate-500">
              New hospital or insurance organisation?{' '}
              <Link to="/register" className="text-sky-600 hover:underline font-semibold">
                Register organisation
              </Link>
            </p>
          </div>
        </div>
      </div>

      {/* Password reset dialog */}
      {resetOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 w-full max-w-md space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Reset Password</h3>
            <form onSubmit={handleForgotPassword} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Account Email</label>
                <input
                  type="email"
                  required
                  value={resetEmail}
                  onChange={(e) => setResetEmail(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">New Password (min 8 chars)</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={resetNewPw}
                  onChange={(e) => setResetNewPw(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
              {resetErr && <p className="text-xs text-rose-600">{resetErr}</p>}
              {resetMsg && <p className="text-xs text-emerald-700 font-medium">{resetMsg}</p>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setResetOpen(false)
                    setResetMsg(null)
                    setResetErr(null)
                  }}
                  className="px-4 py-2 text-sm text-slate-600 hover:text-slate-900"
                >
                  Close
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm font-semibold bg-sky-600 hover:bg-sky-700 text-white rounded-lg"
                >
                  Update Password
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
