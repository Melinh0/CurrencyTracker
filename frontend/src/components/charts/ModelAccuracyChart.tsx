import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { useIsDark, chartTheme } from '@/lib/hooks'
import type { ModelResponse } from '@/lib/api'

interface ModelAccuracyChartProps {
  models: ModelResponse[]
  height?: number
}

export function ModelAccuracyChart({ models, height = 260 }: ModelAccuracyChartProps) {
  const isDark = useIsDark()
  const theme = chartTheme(isDark)

  const data = models
    .filter((m) => m.val_rmse != null || m.test_rmse != null)
    .map((m) => ({
      name: m.model_type,
      val_rmse: m.val_rmse ?? null,
      test_rmse: m.test_rmse ?? null,
    }))

  if (!data.length) return null

  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={theme.grid} vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: theme.tick }} axisLine={{ stroke: theme.axis }} tickLine={false} />
          <YAxis
            tick={{ fontSize: 11, fill: theme.tick }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(v: number) => v.toFixed(4)}
            width={70}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: theme.tooltipBg,
              border: `1px solid ${theme.tooltipBorder}`,
              borderRadius: '8px',
              color: theme.tooltipText,
            }}
            labelStyle={{ color: theme.tooltipText }}
            itemStyle={{ color: theme.tooltipText }}
            formatter={(value: number, name: string) => [
              typeof value === 'number' ? value.toFixed(6) : value,
              name === 'val_rmse' ? 'RMSE validação' : name === 'test_rmse' ? 'RMSE teste' : name,
            ]}
          />
          <Legend wrapperStyle={{ paddingTop: '12px', color: theme.tick }} />
          <Bar dataKey="val_rmse" name="RMSE validação" fill="#0ea5e9" radius={[4, 4, 0, 0]} isAnimationActive={false} />
          <Bar dataKey="test_rmse" name="RMSE teste" fill="#f97316" radius={[4, 4, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
