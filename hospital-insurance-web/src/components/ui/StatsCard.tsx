import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

interface StatsCardProps {
  label: string
  value: string | number
  subtitle?: string
  icon?: LucideIcon
  accent?: 'blue' | 'teal' | 'amber' | 'rose' | 'indigo'
  trend?: string
  trendDirection?: 'up' | 'down' | 'neutral'
}

const accentStyles = {
  blue: 'bg-sky-50 text-sky-600',
  teal: 'bg-teal-50 text-teal-600',
  amber: 'bg-amber-50 text-amber-600',
  rose: 'bg-rose-50 text-rose-600',
  indigo: 'bg-indigo-50 text-indigo-600',
}

export function StatsCard({
  label,
  value,
  subtitle,
  icon: Icon,
  accent = 'blue',
  trend,
  trendDirection,
}: StatsCardProps) {
  return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1.5">{value}</p>
          {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${accentStyles[accent]}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {trend && (
        <div className="flex items-center gap-1 mt-3 pt-2 border-t border-slate-100">
          {trendDirection === 'up' && <TrendingUp className="w-3.5 h-3.5 text-emerald-600" />}
          {trendDirection === 'down' && <TrendingDown className="w-3.5 h-3.5 text-rose-500" />}
          {trendDirection === 'neutral' && <Minus className="w-3.5 h-3.5 text-slate-400" />}
          <span
            className={`text-xs font-medium ${
              trendDirection === 'up'
                ? 'text-emerald-600'
                : trendDirection === 'down'
                  ? 'text-rose-500'
                  : 'text-slate-500'
            }`}
          >
            {trend}
          </span>
        </div>
      )}
    </div>
  )
}
