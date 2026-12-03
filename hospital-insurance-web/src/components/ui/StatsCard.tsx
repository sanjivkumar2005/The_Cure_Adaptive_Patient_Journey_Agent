import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

interface StatsCardProps {
  label: string
  value: string | number
  trend?: string
  trendDirection?: 'up' | 'down' | 'neutral'
}

export function StatsCard({ label, value, trend, trendDirection }: StatsCardProps) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5">
      <p className="text-sm text-gray-500 mb-1">{label}</p>
      <p className="text-2xl font-semibold text-gray-900">{value}</p>
      {trend && (
        <div className="flex items-center gap-1 mt-2">
          {trendDirection === 'up' && <TrendingUp className="w-4 h-4 text-green-600" />}
          {trendDirection === 'down' && <TrendingDown className="w-4 h-4 text-red-500" />}
          {trendDirection === 'neutral' && <Minus className="w-4 h-4 text-gray-400" />}
          <span
            className={`text-xs font-medium ${
              trendDirection === 'up'
                ? 'text-green-600'
                : trendDirection === 'down'
                  ? 'text-red-500'
                  : 'text-gray-400'
            }`}
          >
            {trend}
          </span>
        </div>
      )}
    </div>
  )
}
