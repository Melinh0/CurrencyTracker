import {
  LineChart,
  Line,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'
import { formatCurrency, formatPercent, formatDate } from '@/lib/utils'
import { useIsDark, chartTheme } from '@/lib/hooks'

interface RateChartProps {
  data: Array<{
    timestamp: string
    rate: number
    bid?: number
    ask?: number
    pct_change?: number
  }>
  baseCurrency: string
  height?: number
  showBollinger?: boolean
  currentRate?: number
}

export function RateChart({
  data,
  baseCurrency,
  height = 400,
  showBollinger = true,
  currentRate,
}: RateChartProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)

  if (!data.length) return null

  // Ordena do mais antigo (esquerda) para o mais recente (direita)
  const sorted = [...data].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  )

  const chartData = sorted.map((d, i) => {
    const prevRate = i > 0 ? sorted[i - 1].rate : d.rate
    const pctChange = prevRate !== 0 ? ((d.rate - prevRate) / prevRate) * 100 : 0

    return {
      ...d,
      date: formatDate(d.timestamp, 'dd/MM'),
      fullDate: formatDate(d.timestamp, 'dd/MM/yyyy HH:mm'),
      pctChange: Number(pctChange.toFixed(2)),
    }
  })

  // Bandas de Bollinger (20 períodos, 2 desvios). Pontos iniciais ficam como
  // undefined para a linha não "cair" até zero.
  let bollingerData: Array<{ upper: number; lower: number; middle: number } | undefined> = []
  if (showBollinger && chartData.length >= 20) {
    const period = 20
    const multiplier = 2

    chartData.forEach((_, i) => {
      if (i >= period - 1) {
        const slice = chartData.slice(i - period + 1, i + 1)
        const rates = slice.map(d => d.rate)
        const mean = rates.reduce((a, b) => a + b, 0) / rates.length
        const std = Math.sqrt(rates.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / rates.length)
        bollingerData[i] = {
          middle: mean,
          upper: mean + multiplier * std,
          lower: mean - multiplier * std,
        }
      } else {
        bollingerData[i] = undefined
      }
    })
  }

  const mergedData = chartData.map((d, i) => ({
    ...d,
    bbUpper: bollingerData[i]?.upper,
    bbLower: bollingerData[i]?.lower,
    bbMiddle: bollingerData[i]?.middle,
  }))

  const rates = chartData.map(d => d.rate)
  const maxRate = Math.max(...rates)
  const minRate = Math.min(...rates)
  const padding = (maxRate - minRate) * 0.1 || 0.01

  const showBB = showBollinger && bollingerData.some(d => d !== undefined)

  return (
    <div className="w-full" style={{ height: `${height}px` }}>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={mergedData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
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
                rate: 'Taxa',
                bid: 'Compra',
                ask: 'Venda',
                bbUpper: 'Banda superior',
                bbLower: 'Banda inferior',
                bbMiddle: 'Média móvel (20)',
                pctChange: 'Variação %',
              }
              if (['rate', 'bid', 'ask', 'bbUpper', 'bbLower', 'bbMiddle'].includes(name)) {
                return [formatCurrency(value, baseCurrency, 4), labels[name] || name]
              }
              if (name === 'pctChange') {
                return [formatPercent(value), labels[name]]
              }
              return [value, labels[name] || name]
            }}
            labelFormatter={(_label, payload) => {
              const item = payload?.[0]?.payload
              return item?.fullDate || String(_label)
            }}
          />
          <Legend
            wrapperStyle={{ paddingTop: '20px', color: theme.tick }}
            formatter={(value: string) => {
              const labels: Record<string, string> = {
                rate: 'Taxa',
                bbUpper: 'Banda superior',
                bbLower: 'Banda inferior',
                bbMiddle: 'Média móvel (20)',
              }
              return labels[value] || value
            }}
          />

          {showBB && (
            <>
              <Line
                type="monotone"
                dataKey="bbUpper"
                name="bbUpper"
                stroke="#3b82f6"
                strokeWidth={1}
                strokeDasharray="4 4"
                dot={false}
                isAnimationActive={false}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="bbLower"
                name="bbLower"
                stroke="#3b82f6"
                strokeWidth={1}
                strokeDasharray="4 4"
                dot={false}
                isAnimationActive={false}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="bbMiddle"
                name="bbMiddle"
                stroke="#3b82f6"
                strokeWidth={1.5}
                strokeDasharray="5 5"
                dot={false}
                isAnimationActive={false}
                connectNulls
              />
            </>
          )}

          <Line
            type="monotone"
            dataKey="rate"
            name="Taxa"
            stroke="#0ea5e9"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 6, strokeWidth: 2, stroke: '#0ea5e9', fill: theme.dotFill }}
            isAnimationActive
          />

          {currentRate && (
            <ReferenceLine
              y={currentRate}
              stroke={theme.refLine}
              strokeWidth={1}
              strokeDasharray="5 5"
              label={{
                value: `Atual: ${formatCurrency(currentRate, baseCurrency, 4)}`,
                position: 'right',
                fill: theme.refLine,
                fontSize: 11,
              }}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

interface RateChangeChartProps {
  data: Array<{
    timestamp: string
    rate: number
    pct_change: number
  }>
  height?: number
}

export function RateChangeChart({ data, height = 200 }: RateChangeChartProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)

  if (!data.length) return null

  const sorted = [...data].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  )

  const chartData = sorted.map((d, i) => {
    const prevRate = i > 0 ? sorted[i - 1].rate : d.rate
    const pct = (d.pct_change ?? (prevRate !== 0 ? ((d.rate - prevRate) / prevRate) * 100 : 0))
    return {
      ...d,
      date: formatDate(d.timestamp, 'dd/MM'),
      fullDate: formatDate(d.timestamp, 'dd/MM/yyyy'),
      pctChange: Number(pct.toFixed(2)),
      pctColor: pct >= 0 ? '#22c55e' : '#ef4444',
    }
  })

  return (
    <div className="w-full" style={{ height: `${height}px` }}>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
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
            tickFormatter={(value) => formatPercent(value)}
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
            formatter={(value: number) => [formatPercent(value), 'Variação']}
            labelFormatter={(_label, payload) => {
              const item = payload?.[0]?.payload
              return item?.fullDate || String(_label)
            }}
          />
          <Bar dataKey="pctChange" name="Variação %" radius={[4, 4, 0, 0]} maxBarSize={30}>
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.pctColor} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

interface ComparisonChartProps {
  data: Array<{
    quote: string
    rate: number
    change_pct: number
    current: number
  }>
  baseCurrency: string
  height?: number
}

export function ComparisonChart({ data, baseCurrency, height = 400 }: ComparisonChartProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)

  if (!data.length) return null

  const sortedData = [...data].sort((a, b) => b.change_pct - a.change_pct)

  return (
    <div className="w-full" style={{ height: `${Math.max(height, sortedData.length * 35)}px` }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={sortedData}
          layout="vertical"
          margin={{ top: 10, right: 30, left: 10, bottom: 10 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} horizontal={false} />
          <XAxis
            type="number"
            tick={{ fontSize: 11, fill: theme.tick }}
            axisLine={{ stroke: theme.axis }}
            tickLine={false}
            tickFormatter={(value) => formatPercent(value)}
          />
          <YAxis
            type="category"
            dataKey="quote"
            tick={{ fontSize: 12, fill: theme.tick }}
            axisLine={false}
            tickLine={false}
            width={60}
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
              if (name === 'rate' || name === 'current') {
                return [formatCurrency(value, baseCurrency, 4), name === 'rate' ? 'Taxa' : 'Atual']
              }
              if (name === 'change_pct') {
                return [formatPercent(value), 'Variação %']
              }
              return [value, name]
            }}
          />
          <Bar dataKey="change_pct" name="Variação %" radius={[0, 4, 4, 0]} maxBarSize={40}>
            {sortedData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.change_pct >= 0 ? '#22c55e' : '#ef4444'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
