import { useEffect, useState } from 'react'
import {
  Area,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { api, type SimulationResponse } from '@/lib/api'
import { formatCurrency, formatDate } from '@/lib/utils'
import { useIsDark, chartTheme } from '@/lib/hooks'

const HORIZONS = [
  { value: '7', label: '7 dias' },
  { value: '14', label: '14 dias' },
  { value: '30', label: '30 dias' },
  { value: '60', label: '60 dias' },
  { value: '90', label: '90 dias' },
]

const VERDICT: Record<string, { label: string; variant: 'success' | 'danger' | 'warning' }> = {
  valoriza: { label: 'Tende a aumentar em reais', variant: 'success' },
  desvaloriza: { label: 'Tende a diminuir em reais', variant: 'danger' },
  estavel: { label: 'Tende a ficar estável', variant: 'warning' },
}

interface SavedValueProjectionProps {
  base?: string
  defaultQuote?: string
}

export function SavedValueProjection({ base = 'BRL', defaultQuote = 'EUR' }: SavedValueProjectionProps) {
  const [quotes, setQuotes] = useState<string[]>([])
  const [quote, setQuote] = useState(defaultQuote)
  const [amount, setAmount] = useState('100')
  const [horizon, setHorizon] = useState('30')
  const [sim, setSim] = useState<SimulationResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const isDark = useIsDark()
  const theme = chartTheme(isDark)

  useEffect(() => {
    api
      .getLatestRates(base)
      .then((rs) => {
        const qs = rs.map((r) => r.quote)
        setQuotes(qs)
        if (qs.length && !qs.includes(quote)) setQuote(qs[0])
      })
      .catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [base])

  useEffect(() => {
    const amt = parseFloat(amount.replace(',', '.'))
    if (!amt || amt <= 0 || !quote) {
      setSim(null)
      return
    }
    setLoading(true)
    const t = setTimeout(async () => {
      try {
        const res = await api.simulateTrade({
          base_currency: base,
          quote_currency: quote,
          amount: amt,
          amount_in_quote: true,
          horizon_days: Number(horizon),
          confidence_level: 0.95,
        })
        setSim(res)
        setError(null)
      } catch {
        setError('Não foi possível projetar agora. Tente outra moeda ou horizonte.')
        setSim(null)
      } finally {
        setLoading(false)
      }
    }, 400)
    return () => clearTimeout(t)
  }, [amount, quote, horizon, base])

  const chartData = sim
    ? [
        {
          date: 'Hoje',
          valor: sim.invested_base,
          band: [sim.invested_base, sim.invested_base] as [number, number],
        },
        ...sim.predictions.map((p) => ({
          date: formatDate(p.date, 'dd/MM'),
          valor: p.future_value,
          band: [p.future_value_lower, p.future_value_upper] as [number, number],
        })),
      ]
    : []

  const verdict = sim ? VERDICT[sim.final.verdict] : null

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          Valor guardado em outra moeda
          <span className="ml-2 text-sm font-normal text-gray-500 dark:text-gray-400">
            quanto vale em reais hoje e para onde tende a ir
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            label="Valor guardado"
            type="number"
            min="0"
            step="any"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="Ex.: 100"
          />
          <Select
            label="Moeda"
            value={quote}
            onChange={setQuote}
            options={quotes.map((q) => ({ value: q, label: q }))}
          />
          <Select
            label="Projeção"
            value={horizon}
            onChange={setHorizon}
            options={HORIZONS}
          />
        </div>

        {error && <p className="text-sm text-danger-600 dark:text-danger-400">{error}</p>}

        {sim && !loading && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
              <div>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {sim.amount} {sim.quote} hoje
                </p>
                <p className="text-xl font-bold font-mono text-gray-900 dark:text-white">
                  {formatCurrency(sim.invested_base, 'BRL', 2)}
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  Previsão em {sim.horizon_days} dias ({formatDate(sim.final.date, 'dd/MM/yyyy')})
                </p>
                <p className="text-xl font-bold font-mono text-gray-900 dark:text-white">
                  {formatCurrency(sim.final.future_value, 'BRL', 2)}
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500 dark:text-gray-400">Variação projetada</p>
                <p
                  className={
                    'text-xl font-bold font-mono ' +
                    (sim.final.pnl >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400')
                  }
                >
                  {sim.final.pnl >= 0 ? '+' : ''}
                  {formatCurrency(sim.final.pnl, 'BRL', 2)} ({sim.final.pnl_pct >= 0 ? '+' : ''}
                  {sim.final.pnl_pct.toFixed(2)}%)
                </p>
              </div>
              {verdict && <Badge variant={verdict.variant}>{verdict.label}</Badge>}
            </div>

            <p className="text-xs text-gray-500 dark:text-gray-400">
              Intervalo de confiança de 95%: entre {formatCurrency(sim.final.future_value_lower, 'BRL', 2)} e{' '}
              {formatCurrency(sim.final.future_value_upper, 'BRL', 2)}. Cotação atual de {sim.base}/{sim.quote}:{' '}
              {formatCurrency(sim.current_rate, 'BRL', 4)}.
            </p>

            <div className="h-[180px] w-full">
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 0 }}>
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
                    tickFormatter={(v: number) => formatCurrency(v, 'BRL', 0)}
                    width={80}
                    domain={['auto', 'auto']}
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
                    formatter={(value: number) => [formatCurrency(value, 'BRL', 2), 'Valor em R$']}
                  />
                  <Area
                    type="monotone"
                    dataKey="band"
                    stroke="none"
                    fill="#0ea5e9"
                    fillOpacity={0.15}
                    isAnimationActive={false}
                    connectNulls
                  />
                  <ReferenceLine
                    y={sim.invested_base}
                    stroke={theme.refLine}
                    strokeDasharray="5 5"
                    label={{ value: 'Hoje', position: 'right', fill: theme.refLine, fontSize: 11 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="valor"
                    name="Valor em R$"
                    stroke="#0ea5e9"
                    strokeWidth={2.5}
                    dot={{ r: 3 }}
                    isAnimationActive={false}
                    connectNulls
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {!sim && !loading && !error && (
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Informe um valor em outra moeda para ver a projeção em reais.
          </p>
        )}
        {loading && <p className="text-sm text-gray-500 dark:text-gray-400">Calculando projeção…</p>}
      </CardContent>
    </Card>
  )
}
