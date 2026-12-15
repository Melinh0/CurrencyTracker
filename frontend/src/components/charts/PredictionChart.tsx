import {
  LineChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'
import { formatCurrency, formatDate, cn } from '@/lib/utils'
import { useIsDark, chartTheme } from '@/lib/hooks'
import type { PredictionResponse } from '@/lib/api'

export interface HistoryPoint {
  timestamp: string
  rate: number
}

interface PredictionChartProps {
  prediction: PredictionResponse
  baseCurrency: string
  currentRate?: number
  history?: HistoryPoint[]
  height?: number
}

export function PredictionChart({
  prediction,
  baseCurrency,
  currentRate,
  history = [],
  height = 400,
}: PredictionChartProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)
  const { predictions, confidence_level = 0.95 } = prediction

  if (!predictions.length) return null

  const histData: any[] = history
    .slice(-120)
    .map((h) => ({
      date: formatDate(h.timestamp, 'dd/MM'),
      fullDate: formatDate(h.timestamp, 'dd/MM/yyyy HH:mm'),
      actual: h.rate,
    }))

  const predData = [...predictions]
    .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
    .map((p) => ({
      date: formatDate(p.date, 'dd/MM'),
      fullDate: formatDate(p.date, 'dd/MM/yyyy'),
      predicted_rate: p.predicted_rate,
      lower_bound: p.lower_bound,
      upper_bound: p.upper_bound,
      band: [p.lower_bound, p.upper_bound] as [number, number],
    }))

  if (currentRate && histData.length) {
    const last = histData[histData.length - 1]
    histData[histData.length - 1] = {
      ...last,
      predicted_rate: currentRate,
      lower_bound: currentRate,
      upper_bound: currentRate,
      band: [currentRate, currentRate] as [number, number],
    }
  }

  const chartData = [...histData, ...predData]

  const allValues = [
    ...chartData.map((d: any) => d.actual),
    ...predictions.map(p => p.predicted_rate),
    ...predictions.map(p => p.upper_bound),
    ...predictions.map(p => p.lower_bound),
  ].filter((v): v is number => typeof v === 'number')
  if (currentRate) allValues.push(currentRate)

  const maxRate = Math.max(...allValues)
  const minRate = Math.min(...allValues)
  const padding = (maxRate - minRate) * 0.15 || 0.01

  return (
    <div className="w-full h-[400px]">
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 11, fill: theme.tick }}
            axisLine={{ stroke: theme.axis }}
            tickLine={false}
            interval="preserveStartEnd"
            minTickGap={40}
          />
          <YAxis
            tick={{ fontSize: 11, fill: theme.tick }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(value) => formatCurrency(value, baseCurrency, 4)}
            domain={[minRate - padding, maxRate + padding]}
            width={80}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: theme.tooltipBg,
              border: `1px solid ${theme.tooltipBorder}`,
              borderRadius: '8px',
              boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.3)',
              color: theme.tooltipText,
            }}
            labelStyle={{ color: theme.tooltipText }}
            itemStyle={{ color: theme.tooltipText }}
            formatter={(value: number, name: string) => {
              const labels: Record<string, string> = {
                actual: 'Histórico',
                predicted_rate: 'Previsão',
                upper_bound: 'Limite superior',
                lower_bound: 'Limite inferior',
              }
              if (name in labels && typeof value === 'number') {
                return [formatCurrency(value, baseCurrency, 4), labels[name]]
              }
              return [value, name]
            }}
            labelFormatter={(_label, payload) => {
              const item = payload?.[0]?.payload
              return item?.fullDate || String(_label)
            }}
          />
          <Legend wrapperStyle={{ paddingTop: '20px', color: theme.tick }} />

          <Area
            type="monotone"
            dataKey="band"
            stroke="none"
            fill="#f97316"
            fillOpacity={0.15}
            isAnimationActive={false}
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="upper_bound"
            name="Limite superior"
            stroke="#f97316"
            strokeWidth={1}
            strokeDasharray="6 4"
            dot={false}
            isAnimationActive={false}
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="lower_bound"
            name="Limite inferior"
            stroke="#f97316"
            strokeWidth={1}
            strokeDasharray="6 4"
            dot={false}
            isAnimationActive={false}
            connectNulls
          />

          <Line
            type="monotone"
            dataKey="actual"
            name="Histórico"
            stroke="#0ea5e9"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="predicted_rate"
            name="Previsão"
            stroke="#f97316"
            strokeWidth={2.5}
            dot={{ r: 5, strokeWidth: 2, stroke: '#f97316', fill: theme.dotFill }}
            activeDot={{ r: 8, strokeWidth: 2, stroke: '#f97316', fill: theme.dotFill }}
            isAnimationActive={true}
            connectNulls
          />

          {currentRate && (
            <ReferenceLine
              y={currentRate}
              stroke={theme.refLine}
              strokeWidth={1.5}
              strokeDasharray="5 5"
              label={{
                value: `Atual: ${formatCurrency(currentRate, baseCurrency, 4)} | IC ${Math.round(confidence_level * 100)}%`,
                position: 'right',
                fill: theme.refLine,
                fontSize: 11,
                fontWeight: 500,
              }}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

interface PredictionTableProps {
  predictions: PredictionResponse['predictions']
  baseCurrency: string
  dateLabels?: Record<string, string>
}

export function PredictionTable({ predictions, baseCurrency }: PredictionTableProps) {
  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 dark:border-gray-700">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gray-50 dark:bg-gray-800">
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">
              Data
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">
              Previsão
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">
              Lim. Inferior
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">
              Lim. Superior
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
          {predictions.map((p) => (
            <tr key={p.date} className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
              <td className="px-4 py-3 text-gray-900 dark:text-white">
                {formatDate(p.date, 'dd/MM/yyyy')}
              </td>
              <td className="px-4 py-3 font-mono font-medium text-gray-900 dark:text-white">
                {formatCurrency(p.predicted_rate, baseCurrency, 4)}
              </td>
              <td className="px-4 py-3 font-mono text-gray-600 dark:text-gray-400">
                {formatCurrency(p.lower_bound, baseCurrency, 4)}
              </td>
              <td className="px-4 py-3 font-mono text-gray-600 dark:text-gray-400">
                {formatCurrency(p.upper_bound, baseCurrency, 4)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

interface PredictionSummaryProps {
  prediction: PredictionResponse
  currentRate?: number
  baseCurrency: string
}

export function PredictionSummary({ prediction, currentRate, baseCurrency }: PredictionSummaryProps) {
  const { confidence_level = 0.95, predictions, horizon_days } = prediction
  const firstPred = predictions[0]
  const lastPred = predictions[predictions.length - 1]
  const modelInfo = prediction.model

  const totalChange = firstPred && lastPred
    ? ((lastPred.predicted_rate - firstPred.predicted_rate) / firstPred.predicted_rate) * 100
    : 0

  const changeFromCurrent = currentRate && firstPred
    ? ((firstPred.predicted_rate - currentRate) / currentRate) * 100
    : 0

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
        <p className="text-sm text-gray-500 dark:text-gray-400">Modelo</p>
        <p className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
          {modelInfo?.model_type || prediction.base || 'Auto'}
        </p>
      </div>
      <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
        <p className="text-sm text-gray-500 dark:text-gray-400">Horizonte</p>
        <p className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">{horizon_days} dias</p>
      </div>
      <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
        <p className="text-sm text-gray-500 dark:text-gray-400">Confiança</p>
        <p className="mt-1 text-lg font-semibold text-gray-900 dark:text-white">
          {Math.round((confidence_level || 0.95) * 100)}%
        </p>
      </div>

      {currentRate && firstPred && (
        <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800 sm:col-span-2">
          <p className="text-sm text-gray-500 dark:text-gray-400">Taxa Atual</p>
          <p className="mt-1 text-2xl font-bold font-mono text-gray-900 dark:text-white">
            {formatCurrency(currentRate, baseCurrency || prediction.base || 'USD', 4)}
          </p>
        </div>
      )}

      {firstPred && (
        <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
          <p className="text-sm text-gray-500 dark:text-gray-400">Previsão Dia 1</p>
          <p className="mt-1 text-2xl font-bold font-mono text-gray-900 dark:text-white">
            {formatCurrency(firstPred.predicted_rate, baseCurrency || prediction.base || 'USD', 4)}
          </p>
        </div>
      )}

      {firstPred && lastPred && (
        <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Variação Total Prevista
          </p>
          <p className={cn(
            'mt-1 text-2xl font-bold font-mono',
            totalChange >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400'
          )}>
            {totalChange >= 0 ? '+' : ''}{totalChange.toFixed(2)}%
          </p>
        </div>
      )}

      {changeFromCurrent !== 0 && (
        <div className="rounded-xl border border-gray-200 bg-white p-5 dark:border-gray-700 dark:bg-gray-800">
          <p className="text-sm text-gray-500 dark:text-gray-400">vs Atual (Dia 1)</p>
          <p className={cn(
            'mt-1 text-2xl font-bold font-mono',
            changeFromCurrent >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400'
          )}>
            {changeFromCurrent >= 0 ? '+' : ''}{changeFromCurrent.toFixed(2)}%
          </p>
        </div>
      )}
    </div>
  )
}
