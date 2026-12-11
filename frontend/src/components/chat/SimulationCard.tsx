import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  ReferenceLine,
} from 'recharts'
import { TrendingUp, TrendingDown, Minus, Wallet, Target, PiggyBank } from 'lucide-react'
import { Badge } from '@/components/ui/Badge'
import { cn, formatCurrency, formatDate, formatPercent } from '@/lib/utils'
import { useIsDark, chartTheme } from '@/lib/hooks'
import type { SimulationResponse } from '@/lib/api'

export const HORIZON_FILTERS = [1, 3, 7, 14, 30, 60, 90]

const VERDICT_META: Record<string, { label: string; variant: 'success' | 'danger' | 'warning'; icon: typeof TrendingUp }> = {
  valoriza: { label: 'Vai valorizar', variant: 'success', icon: TrendingUp },
  desvaloriza: { label: 'Vai desvalorizar', variant: 'danger', icon: TrendingDown },
  estavel: { label: 'Tende a ficar estável', variant: 'warning', icon: Minus },
}

interface SimulationCardProps {
  simulation: SimulationResponse
  onHorizonChange?: (days: number) => void
  loading?: boolean
}

export function SimulationCard({ simulation, onHorizonChange, loading }: SimulationCardProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)
  const { final, base, quote, predictions, horizon_days } = simulation
  const verdict = VERDICT_META[final.verdict] || VERDICT_META.estavel
  const VerdictIcon = verdict.icon
  const pnlColor = final.pnl_pct > 0 ? '#22c55e' : final.pnl_pct < 0 ? '#ef4444' : '#9ca3af'

  const chartData = predictions.map((p) => ({
    ...p,
    label: formatDate(p.date, 'dd/MM'),
    fullDate: formatDate(p.date, 'dd/MM/yyyy'),
  }))

  const values = [
    ...predictions.map((p) => p.future_value),
    ...predictions.map((p) => p.future_value_upper),
    ...predictions.map((p) => p.future_value_lower),
    simulation.invested_base,
  ]
  const maxV = Math.max(...values)
  const minV = Math.min(...values)
  const pad = (maxV - minV) * 0.12 || 1

  return (
    <div className="mt-3 w-full max-w-xl rounded-xl border border-gray-200 bg-white p-4 shadow-sm dark:border-gray-700 dark:bg-gray-800/80">
      {}
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={verdict.variant} size="md">
          <VerdictIcon className="h-3.5 w-3.5" />
          {verdict.label}
        </Badge>
        <span className={cn('font-mono text-sm font-bold', final.pnl_pct >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400')}>
          {formatPercent(final.pnl_pct)}
        </span>
        <span className="text-xs text-gray-500 dark:text-gray-400">
          em {horizon_days} {horizon_days === 1 ? 'dia' : 'dias'} ({formatDate(final.date, 'dd/MM/yyyy')})
        </span>
      </div>

      {}
      <div className="mt-3 grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
        <div className="rounded-lg bg-gray-50 p-2.5 dark:bg-gray-900/60">
          <p className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <Wallet className="h-3.5 w-3.5" /> Aplicado
          </p>
          <p className="mt-0.5 font-mono font-semibold text-gray-900 dark:text-white">
            {formatCurrency(simulation.invested_base, base, 2)}
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            ≈ {simulation.units.toFixed(4)} {quote}
          </p>
        </div>
        <div className="rounded-lg bg-gray-50 p-2.5 dark:bg-gray-900/60">
          <p className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <Target className="h-3.5 w-3.5" /> Taxa atual / prevista
          </p>
          <p className="mt-0.5 font-mono font-semibold text-gray-900 dark:text-white">
            {formatCurrency(simulation.current_rate, base, 4)}
          </p>
          <p className={cn('font-mono text-xs font-medium', final.pnl_pct >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400')}>
            → {formatCurrency(final.predicted_rate, base, 4)}
          </p>
        </div>
        <div className="rounded-lg bg-gray-50 p-2.5 dark:bg-gray-900/60">
          <p className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <PiggyBank className="h-3.5 w-3.5" /> Valor futuro (previsão)
          </p>
          <p className="mt-0.5 font-mono font-semibold text-gray-900 dark:text-white">
            {formatCurrency(final.future_value, base, 2)}
          </p>
          <p className={cn('font-mono text-xs font-medium', final.pnl >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400')}>
            {formatCurrency(final.pnl, base, 2)} ({formatPercent(final.pnl_pct)})
          </p>
        </div>
      </div>

      <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
        Intervalo de confiança de {Math.round(simulation.confidence_level * 100)}%: entre{' '}
        <span className="font-mono">{formatCurrency(final.future_value_lower, base, 2)}</span> e{' '}
        <span className="font-mono">{formatCurrency(final.future_value_upper, base, 2)}</span>.
      </p>

      {}
      <div className="mt-3 h-[180px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} vertical={false} />
            <XAxis dataKey="label" tick={{ fontSize: 10, fill: theme.tick }} axisLine={{ stroke: theme.axis }} tickLine={false} minTickGap={24} />
            <YAxis
              tick={{ fontSize: 10, fill: theme.tick }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => formatCurrency(v, base, 0)}
              domain={[minV - pad, maxV + pad]}
              width={64}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: theme.tooltipBg,
                border: `1px solid ${theme.tooltipBorder}`,
                borderRadius: '8px',
                color: theme.tooltipText,
                fontSize: 12,
              }}
              formatter={(value: number, name: string) => {
                const labels: Record<string, string> = {
                  future_value: 'Valor projetado',
                  future_value_upper: 'Limite superior',
                  future_value_lower: 'Limite inferior',
                }
                return [formatCurrency(value, base, 2), labels[name] || name]
              }}
              labelFormatter={(_l, payload) => (payload?.[0]?.payload as { fullDate?: string })?.fullDate || String(_l)}
            />
            <Area type="monotone" dataKey="future_value_upper" stroke="none" fill={pnlColor} fillOpacity={0.08} isAnimationActive={false} />
            <Area type="monotone" dataKey="future_value_lower" stroke="none" fill={pnlColor} fillOpacity={0.08} isAnimationActive={false} />
            <Line type="monotone" dataKey="future_value" name="Valor projetado" stroke={pnlColor} strokeWidth={2.5} dot={false} isAnimationActive />
            <ReferenceLine
              y={simulation.invested_base}
              stroke={theme.refLine}
              strokeDasharray="4 4"
              label={{ value: 'Investido', position: 'right', fill: theme.refLine, fontSize: 10 }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {}
      {onHorizonChange && (
        <div className="mt-3">
          <p className="mb-1.5 text-xs font-medium text-gray-500 dark:text-gray-400">
            Horizonte da simulação (dias):
          </p>
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filtro de dias">
            {HORIZON_FILTERS.map((h) => (
              <button
                key={h}
                type="button"
                disabled={loading}
                onClick={() => onHorizonChange(h)}
                aria-pressed={h === horizon_days}
                className={cn(
                  'rounded-full border px-2.5 py-1 text-xs font-medium transition-colors disabled:opacity-50',
                  h === horizon_days
                    ? 'border-primary-600 bg-primary-600 text-white'
                    : 'border-gray-300 bg-white text-gray-600 hover:bg-gray-100 dark:border-gray-600 dark:bg-gray-800 dark:text-gray-300 dark:hover:bg-gray-700'
                )}
              >
                {h}d
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
