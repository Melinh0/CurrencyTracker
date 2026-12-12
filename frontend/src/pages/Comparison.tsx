import { useState, useEffect, useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { RefreshCw, ArrowUp, ArrowDown, Minus } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Badge } from '@/components/ui/Badge'
import { ComparisonChart } from '@/components/charts/RateChart'
import { api, type ExchangeRateLatest, type CurrencyInfo } from '@/lib/api'
import { formatCurrency, formatRelativeTime, cn, formatPercent } from '@/lib/utils'

const TIME_RANGES = [
  { value: '7', label: '7 dias' },
  { value: '30', label: '30 dias' },
  { value: '90', label: '90 dias' },
  { value: '180', label: '180 dias' },
  { value: '365', label: '1 ano' },
]

const MAJORS = ['USD', 'EUR', 'GBP', 'JPY']

export function Comparison() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [rates, setRates] = useState<ExchangeRateLatest[]>([])
  const [currencyMap, setCurrencyMap] = useState<Map<string, CurrencyInfo>>(new Map())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const baseCurrency = searchParams.get('base') || 'BRL'
  const timeRange = searchParams.get('range') || '30'
  const selectedQuotes = useMemo(() => {
    const param = searchParams.get('quotes')
    if (param === null) return MAJORS
    return param.split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
  }, [searchParams])
  const selectedKey = selectedQuotes.join(',')

  // Sempre busca os pares contra o BRL (a base que existe no banco) e
  // converte para a moeda base escolhida pelo usuario (taxas cruzadas).
  const fetchData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const ratesData = await api.getLatestRates('BRL')
      setRates(ratesData)
    } catch (err) {
      setError('Erro ao carregar taxas. Verifique sua conexão.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  useEffect(() => {
    api.getCurrencyConfig()
      .then(cfg => {
        const map = new Map<string, CurrencyInfo>()
        cfg.currencies.forEach(c => map.set(c.code.toUpperCase(), c))
        setCurrencyMap(map)
      })
      .catch(() => {})
  }, [])

  const [changes, setChanges] = useState<Map<string, number>>(new Map())
  const [historyLoading, setHistoryLoading] = useState<Set<string>>(new Set())

  // Variação no período: busca a historica de cada moeda selecionada
  // (vs BRL) e depois converte a variação relativa para a base escolhida.
  useEffect(() => {
    if (!rates.length) return

    const needed = new Set<string>(selectedQuotes)
    if (baseCurrency !== 'BRL') needed.add(baseCurrency)

    const fetchHistory = async () => {
      const brlChanges = new Map<string, number>()
      const loadingSet = new Set<string>(needed)
      setHistoryLoading(loadingSet)

      await Promise.all(
        Array.from(needed).map(async (code) => {
          try {
            const history = await api.getRatesHistory({
              base: 'BRL',
              quote: code,
              start_date: new Date(Date.now() - Number(timeRange) * 24 * 60 * 60 * 1000).toISOString(),
              end_date: new Date().toISOString(),
              limit: 1000,
            })

            const sorted = [...history].sort(
              (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
            )
            if (sorted.length >= 2) {
              const first = sorted[0].rate
              const last = sorted[sorted.length - 1].rate
              brlChanges.set(code, ((last - first) / first) * 100)
            } else {
              brlChanges.set(code, 0)
            }
          } catch {
            brlChanges.set(code, 0)
          } finally {
            loadingSet.delete(code)
            setHistoryLoading(new Set(loadingSet))
          }
        })
      )

      const baseChange = baseCurrency === 'BRL' ? 0 : (brlChanges.get(baseCurrency) ?? 0)
      const denom = 1 + baseChange / 100
      const relative = new Map<string, number>()
      selectedQuotes.forEach(q => {
        const c = brlChanges.get(q)
        relative.set(q, c === undefined ? 0 : ((1 + c / 100) / denom - 1) * 100)
      })
      setChanges(relative)
    }

    fetchHistory()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rates, baseCurrency, timeRange, selectedKey])

  const handleRefresh = () => {
    fetchData()
  }

  const handleBaseChange = (value: string) => {
    const next = selectedQuotes.filter(q => q !== value)
    setSearchParams({
      ...Object.fromEntries(searchParams),
      base: value,
      quotes: next.join(','),
    })
  }

  const handleRangeChange = (value: string) => {
    setSearchParams({ ...Object.fromEntries(searchParams), range: value })
  }

  const toggleQuote = (code: string) => {
    const next = selectedQuotes.includes(code)
      ? selectedQuotes.filter(q => q !== code)
      : [...selectedQuotes, code]
    setSearchParams({ ...Object.fromEntries(searchParams), quotes: next.join(',') })
  }

  const setQuotes = (codes: string[]) => {
    setSearchParams({ ...Object.fromEntries(searchParams), quotes: codes.join(',') })
  }

  // --- Conversão de taxas (cruzadas via BRL) ---
  const rowFor = (code: string) => rates.find(r => r.quote === code)

  const rateOf = (base: string, quote: string): number | null => {
    if (base === quote) return 1
    if (base === 'BRL') return rowFor(quote)?.rate ?? null
    if (quote === 'BRL') {
      const r = rowFor(base)
      return r ? 1 / r.rate : null
    }
    const rb = rowFor(base)
    const rq = rowFor(quote)
    return rb && rq ? rq.rate / rb.rate : null
  }

  const bidAskOf = (base: string, quote: string): { bid: number | null; ask: number | null } => {
    if (base === quote) return { bid: 1, ask: 1 }
    if (base === 'BRL') {
      const r = rowFor(quote)
      return { bid: r?.bid ?? null, ask: r?.ask ?? null }
    }
    if (quote === 'BRL') {
      const r = rowFor(base)
      return r && r.bid && r.ask ? { bid: 1 / r.ask, ask: 1 / r.bid } : { bid: null, ask: null }
    }
    const rb = rowFor(base)
    const rq = rowFor(quote)
    if (!rb || !rq) return { bid: null, ask: null }
    return {
      bid: rq.bid && rb.ask ? rq.bid / rb.ask : null,
      ask: rq.ask && rb.bid ? rq.ask / rb.bid : null,
    }
  }

  const availableQuotes = rates.map(r => r.quote).filter(q => q !== baseCurrency)

  const baseOptions = useMemo(() => {
    const codes = Array.from(currencyMap.keys())
    if (!codes.length) return [{ value: 'BRL', label: 'BRL — Real Brasileiro' }]
    codes.sort((a, b) => (a === 'BRL' ? -1 : b === 'BRL' ? 1 : a.localeCompare(b)))
    return codes.map(c => ({ value: c, label: `${c} — ${currencyMap.get(c)?.name || c}` }))
  }, [currencyMap])

  const comparisonData = selectedQuotes
    .map(quote => {
      const rate = rateOf(baseCurrency, quote)
      if (rate === null) return null
      return {
        quote,
        rate,
        change_pct: changes.get(quote) || 0,
        current: rate,
      }
    })
    .filter((d): d is { quote: string; rate: number; change_pct: number; current: number } => d !== null)
    .sort((a, b) => b.change_pct - a.change_pct)

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Comparação de Moedas</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Performance relativa vs {baseCurrency} nos últimos {TIME_RANGES.find(r => r.value === timeRange)?.label}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select
            value={baseCurrency}
            onChange={handleBaseChange}
            options={baseOptions}
            placeholder="Moeda Base"
            className="w-56"
          />
          <Select
            value={timeRange}
            onChange={handleRangeChange}
            options={TIME_RANGES}
            className="w-32"
          />
          <Button variant="secondary" size="sm" onClick={handleRefresh} loading={loading}>
            <RefreshCw className="h-4 w-4" />
            Atualizar
          </Button>
        </div>
      </div>

      {/* Seleção de moedas para comparar */}
      <Card>
        <CardContent>
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 text-sm font-medium text-gray-700 dark:text-gray-300">
              Moedas para comparar:
            </span>
            {availableQuotes.map(code => {
              const active = selectedQuotes.includes(code)
              return (
                <button
                  key={code}
                  type="button"
                  onClick={() => toggleQuote(code)}
                  aria-pressed={active}
                  className={cn(
                    'rounded-full border px-3 py-1.5 text-sm font-medium transition-colors',
                    active
                      ? 'border-primary-500 bg-primary-50 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300'
                      : 'border-gray-300 text-gray-600 hover:bg-gray-100 dark:border-gray-600 dark:text-gray-400 dark:hover:bg-gray-800'
                  )}
                  title={currencyMap.get(code)?.name}
                >
                  {code}
                  <span className="ml-1.5 text-xs font-normal opacity-70">
                    {currencyMap.get(code)?.name}
                  </span>
                </button>
              )
            })}
            <span className="mx-1 h-5 w-px bg-gray-200 dark:bg-gray-700" />
            <button
              type="button"
              onClick={() => setQuotes(availableQuotes)}
              className="rounded-full px-3 py-1.5 text-sm text-primary-600 hover:bg-primary-50 dark:text-primary-400 dark:hover:bg-primary-900/20"
            >
              Todas
            </button>
            <button
              type="button"
              onClick={() => setQuotes(MAJORS.filter(m => availableQuotes.includes(m)))}
              className="rounded-full px-3 py-1.5 text-sm text-primary-600 hover:bg-primary-50 dark:text-primary-400 dark:hover:bg-primary-900/20"
            >
              Principais
            </button>
            {selectedQuotes.length > 0 && (
              <button
                type="button"
                onClick={() => setQuotes([])}
                className="rounded-full px-3 py-1.5 text-sm text-gray-500 hover:bg-gray-100 dark:text-gray-400 dark:hover:bg-gray-800"
              >
                Limpar
              </button>
            )}
          </div>
        </CardContent>
      </Card>

      {error && (
        <div className="rounded-lg border border-danger-200 bg-danger-50 p-4 dark:border-danger-800 dark:bg-danger-900/30">
          <p className="text-danger-600 dark:text-danger-400">{error}</p>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Variação Percentual vs {baseCurrency}</CardTitle>
        </CardHeader>
        <CardContent>
          {comparisonData.length > 0 ? (
            <ComparisonChart
              data={comparisonData}
              baseCurrency={baseCurrency}
              height={Math.max(400, comparisonData.length * 35)}
            />
          ) : (
            <div className="h-64 flex flex-col items-center justify-center gap-2 text-gray-500 dark:text-gray-400">
              <p>Nenhuma moeda selecionada</p>
              <p className="text-sm">Toque em uma moeda acima para adicioná-la à comparação.</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Detalhes das Taxas</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-700">
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Moeda</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Taxa Atual</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Compra</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Venda</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Spread</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">
                    <span className="flex items-center gap-1">
                      Var. {TIME_RANGES.find(r => r.value === timeRange)?.label}
                      {historyLoading.size > 0 && (
                        <span className="animate-spin h-4 w-4 border-b-2 border-primary-600 rounded-full" />
                      )}
                    </span>
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Fonte</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider dark:text-gray-400">Atualizado</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 dark:divide-gray-700">
                {comparisonData.map((data) => {
                  const rate = rowFor(data.quote)
                  const { bid, ask } = bidAskOf(baseCurrency, data.quote)
                  const change = changes.get(data.quote) || 0
                  const isLoading = historyLoading.has(data.quote)

                  return (
                    <tr key={data.quote} className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
                      <td className="px-4 py-3 font-medium text-gray-900 dark:text-white">
                        {data.quote}
                        {currencyMap.get(data.quote) && (
                          <span className="block text-xs font-normal text-gray-500 dark:text-gray-400">
                            {currencyMap.get(data.quote)!.name}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-gray-900 dark:text-white">{formatCurrency(data.rate, baseCurrency, 4)}</td>
                      <td className="px-4 py-3 font-mono text-success-600 dark:text-success-400">{bid ? formatCurrency(bid, baseCurrency, 4) : '—'}</td>
                      <td className="px-4 py-3 font-mono text-danger-600 dark:text-danger-400">{ask ? formatCurrency(ask, baseCurrency, 4) : '—'}</td>
                      <td className="px-4 py-3">
                        {rate?.spread ? (
                          <Badge variant={rate.spread > 1 ? 'warning' : 'success'}>{formatPercent(rate.spread)}</Badge>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {isLoading ? (
                          <div className="h-4 w-16 animate-pulse bg-gray-200 rounded dark:bg-gray-700" />
                        ) : (
                          <span className={cn(
                            'font-mono font-medium',
                            change > 0 ? 'text-success-600 dark:text-success-400' :
                            change < 0 ? 'text-danger-600 dark:text-danger-400' :
                            'text-gray-500 dark:text-gray-400'
                          )}>
                            {change > 0 && <ArrowUp className="inline h-3.5 w-3.5" />}
                            {change < 0 && <ArrowDown className="inline h-3.5 w-3.5" />}
                            {change === 0 && !isLoading && <Minus className="inline h-3.5 w-3.5" />}
                            {isLoading ? '...' : formatPercent(change)}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-gray-500 dark:text-gray-400">{rate?.source}</td>
                      <td className="px-4 py-3 text-gray-500 dark:text-gray-400">{rate ? formatRelativeTime(rate.timestamp) : '—'}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Melhor Performance', value: comparisonData[0]?.quote || '—', change: comparisonData[0]?.change_pct },
          { label: 'Pior Performance', value: comparisonData[comparisonData.length - 1]?.quote || '—', change: comparisonData[comparisonData.length - 1]?.change_pct },
          { label: 'Moedas Positivas', value: String(comparisonData.filter(d => d.change_pct > 0).length) },
          { label: 'Moedas Negativas', value: String(comparisonData.filter(d => d.change_pct < 0).length) },
        ].map((stat, i) => (
          <Card key={i}>
            <CardContent className="py-4">
              <p className="text-sm text-gray-500 dark:text-gray-400">{stat.label}</p>
              <p className="mt-1 text-2xl font-bold text-gray-900 dark:text-white">{stat.value}</p>
              {stat.change !== undefined && (
                <p className={cn(
                  'mt-1 text-sm font-mono',
                  stat.change > 0 ? 'text-success-600 dark:text-success-400' :
                  stat.change < 0 ? 'text-danger-600 dark:text-danger-400' :
                  'text-gray-500 dark:text-gray-400'
                )}>
                  {stat.change > 0 ? '+' : ''}{stat.change.toFixed(2)}%
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
