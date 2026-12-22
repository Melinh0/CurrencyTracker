import { useEffect, useMemo, useState } from 'react'
import {
  ShieldCheck,
  PiggyBank,
  Clock,
  Coins,
  AlertTriangle,
  TrendingUp,
  MapPin,
  Wallet,
  BarChart3,
} from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import {
  api,
  type CurrencyInvestmentProfile,
  type PassiveInstrument,
  type InvestmentSummary,
  type CompareResult,
} from '@/lib/api'
import { formatCurrency, formatPercent, formatNumber, cn } from '@/lib/utils'

const FLAGS: Record<string, string> = {
  BRL: '🇧🇷',
  USD: '🇺🇸',
  EUR: '🇪🇺',
  GBP: '🇬🇧',
  JPY: '🇯🇵',
  CHF: '🇨🇭',
  AUD: '🇦🇺',
  CAD: '🇨🇦',
}

const RISK_BADGE: Record<string, { variant: 'success' | 'warning' | 'danger'; label: string }> = {
  zero: { variant: 'success', label: 'Risco zero' },
  baixo: { variant: 'warning', label: 'Baixo risco' },
  moderado: { variant: 'danger', label: 'Risco moderado' },
}

type FilterKey = 'todos' | 'zero' | 'baixo' | 'moderado'

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: 'todos', label: 'Todos' },
  { key: 'zero', label: 'Risco zero' },
  { key: 'baixo', label: 'Baixo risco' },
  { key: 'moderado', label: 'Risco moderado' },
]

const PERIODS = [7, 30, 90, 180, 365]

const AMOUNT_PRESETS = [100, 1000, 10000]

export function Investments() {
  const [summaries, setSummaries] = useState<InvestmentSummary[]>([])
  const [currency, setCurrency] = useState('BRL')
  const [profile, setProfile] = useState<CurrencyInvestmentProfile | null>(null)
  const [instrumentId, setInstrumentId] = useState<string>('')
  const [amount, setAmount] = useState<number>(10000)
  const [days, setDays] = useState<number>(30)
  const [filter, setFilter] = useState<FilterKey>('todos')
  const [sortBy, setSortBy] = useState('yield_desc')
  const [compare, setCompare] = useState<CompareResult | null>(null)
  const [loadingProfile, setLoadingProfile] = useState(true)
  const [loadingCompare, setLoadingCompare] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getInvestmentSummaries()
      .then(items => {
        setSummaries(items)
        if (items.length && !items.some(i => i.currency === currency)) {
          setCurrency(items[0].currency)
        }
      })
      .catch(() => setError('Não foi possível carregar as opções de investimento.'))
  }, [])

  useEffect(() => {
    let active = true
    setLoadingProfile(true)
    setCompare(null)
    api.getInvestmentProfile(currency)
      .then(p => {
        if (!active) return
        setProfile(p)
        setInstrumentId(p.instruments[0]?.id || '')
        setFilter('todos')
        setError(null)
      })
      .catch(() => active && setError('Não foi possível carregar as opções desta moeda.'))
      .finally(() => active && setLoadingProfile(false))
    return () => {
      active = false
    }
  }, [currency])

  useEffect(() => {
    if (!amount || amount <= 0) return
    let active = true
    setLoadingCompare(true)
    const timer = setTimeout(() => {
      api.compareInvestment({ currency, amount, days })
        .then(res => active && setCompare(res))
        .catch(() => active && setCompare(null))
        .finally(() => active && setLoadingCompare(false))
    }, 250)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [currency, amount, days])

  const instrument: PassiveInstrument | undefined = useMemo(
    () => profile?.instruments.find(i => i.id === instrumentId) || profile?.instruments[0],
    [profile, instrumentId]
  )

  const selectedResult = useMemo(
    () => compare?.items.find(i => i.instrument_id === instrument?.id) || compare?.items[0],
    [compare, instrument]
  )

  const visibleInstruments = useMemo(() => {
    if (!profile) return []
    const list = filter === 'todos'
      ? [...profile.instruments]
      : profile.instruments.filter(i => i.risk === filter)
    if (sortBy === 'yield_asc') {
      list.sort((a, b) => a.reference_yield_pct - b.reference_yield_pct)
    } else if (sortBy === 'liquidez') {
      list.sort((a, b) => Number(b.daily_accrual) - Number(a.daily_accrual) || b.reference_yield_pct - a.reference_yield_pct)
    } else {
      list.sort((a, b) => b.reference_yield_pct - a.reference_yield_pct)
    }
    return list
  }, [profile, filter, sortBy])

  const maxGain = useMemo(
    () => Math.max(...(compare?.items.map(i => i.gain) || [0]), 0),
    [compare]
  )

  const periodLabel = days === 365 ? '1 ano' : `${days} dias`

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-gray-900 dark:text-white">
          <PiggyBank className="h-6 w-6 text-primary-600" />
          Onde investir sem risco
        </h1>
        <p className="max-w-3xl text-sm text-gray-500 dark:text-gray-400">
          Opções de nenhum e pouco risco para render em euro, dólar, real e outras moedas —
          com o rendimento, o lugar certo para aplicar e quanto renderia. Página informativa,
          não é recomendação de investimento.
        </p>
      </div>

      <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
        {summaries.map(s => {
          const active = s.currency === currency
          return (
            <button
              key={s.currency}
              onClick={() => setCurrency(s.currency)}
              className={cn(
                'flex shrink-0 items-center gap-2 rounded-xl border px-4 py-2.5 text-left transition-all',
                active
                  ? 'border-primary-600 bg-primary-600 text-white shadow-md shadow-primary-600/20'
                  : 'border-gray-200 bg-white text-gray-700 hover:border-primary-300 hover:bg-primary-50 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-300 dark:hover:border-primary-700 dark:hover:bg-primary-900/30'
              )}
            >
              <span className="text-lg leading-none">{FLAGS[s.currency] || '💱'}</span>
              <span className="flex flex-col">
                <span className="text-sm font-semibold leading-tight">{s.currency}</span>
                <span className={cn(
                  'text-xs leading-tight',
                  active ? 'text-primary-100' : 'text-gray-500 dark:text-gray-400'
                )}>
                  {s.risk_free_rate_name} {formatNumber(s.risk_free_reference_pct, 2)}%
                </span>
              </span>
            </button>
          )
        })}
      </div>

      {error && (
        <div className="rounded-lg border border-danger-200 bg-danger-50 p-4 text-sm text-danger-600 dark:border-danger-800 dark:bg-danger-900/30 dark:text-danger-400">
          {error}
        </div>
      )}

      {loadingProfile && !profile && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-gray-400">Carregando opções...</CardContent>
        </Card>
      )}

      {profile && (
        <>
          <Card>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="flex items-center gap-3">
                  <span className="text-4xl leading-none">{FLAGS[profile.currency] || '💱'}</span>
                  <div>
                    <h2 className="text-lg font-bold text-gray-900 dark:text-white">
                      {profile.currency_name} ({profile.currency})
                    </h2>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{profile.summary}</p>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="success">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    {profile.risk_free_rate_name}: {formatNumber(profile.risk_free_reference_pct, 2)}% ao ano
                  </Badge>
                  {profile.rate_to_brl ? (
                    <Badge variant="default">
                      1 {profile.currency} = {formatCurrency(profile.rate_to_brl, 'BRL', 4)}
                    </Badge>
                  ) : null}
                  <Badge variant="info">{profile.instruments.length} opções</Badge>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <div className="rounded-xl bg-primary-50 p-4 dark:bg-primary-900/30">
                  <p className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-primary-600 dark:text-primary-400">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Proteção
                  </p>
                  <p className="mt-1 text-sm font-medium text-primary-900 dark:text-primary-100">
                    {profile.deposit_guarantee}
                  </p>
                </div>
                <div className="rounded-xl bg-gray-50 p-4 dark:bg-gray-900/50">
                  <p className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                    <Wallet className="h-3.5 w-3.5" />
                    Como aplicar
                  </p>
                  <p className="mt-1 text-sm text-gray-700 dark:text-gray-300">{profile.wallet_note}</p>
                </div>
                <div className="rounded-xl bg-gray-50 p-4 dark:bg-gray-900/50">
                  <p className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                    <TrendingUp className="h-3.5 w-3.5" />
                    Referência sem risco
                  </p>
                  <p className="mt-1 text-sm text-gray-700 dark:text-gray-300">
                    {profile.risk_free_rate_name} a {formatNumber(profile.risk_free_reference_pct, 2)}% ao ano
                    — a régua para comparar todas as opções abaixo.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-primary-600" />
                Simulador e comparação
              </CardTitle>
              <div className="flex flex-wrap items-end gap-3">
                <div className="w-40">
                  <Input
                    label={`Valor (${profile.currency})`}
                    type="number"
                    min={0}
                    value={amount}
                    onChange={e => setAmount(Number(e.target.value))}
                  />
                </div>
                <div className="flex gap-1.5 pb-0.5">
                  {AMOUNT_PRESETS.map(preset => (
                    <Button
                      key={preset}
                      variant={amount === preset ? 'primary' : 'secondary'}
                      size="sm"
                      onClick={() => setAmount(preset)}
                    >
                      {formatCurrency(preset, profile.currency, 0)}
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                  Prazo
                </span>
                {PERIODS.map(p => (
                  <Button
                    key={p}
                    variant={days === p ? 'primary' : 'secondary'}
                    size="sm"
                    onClick={() => setDays(p)}
                  >
                    {p === 365 ? '1 ano' : `${p} dias`}
                  </Button>
                ))}
                <div className="w-28">
                  <Input
                    type="number"
                    min={1}
                    value={days}
                    onChange={e => setDays(Number(e.target.value))}
                    aria-label="Prazo em dias"
                  />
                </div>
              </div>

              {selectedResult && instrument && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                      Valor final com {instrument.name}
                    </p>
                    <p className="mt-1 text-2xl font-bold text-gray-900 dark:text-white">
                      {formatCurrency(selectedResult.final_value, profile.currency, 2)}
                    </p>
                    {selectedResult.final_value_brl != null && (
                      <p className="mt-1 text-xs text-gray-400">
                        ≈ {formatCurrency(selectedResult.final_value_brl, 'BRL', 2)} na cotação atual
                      </p>
                    )}
                  </div>
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                      Ganho em {periodLabel}
                    </p>
                    <p className="mt-1 text-2xl font-bold text-success-600 dark:text-success-400">
                      {formatCurrency(selectedResult.gain, profile.currency, 2)}
                    </p>
                    {selectedResult.gain_brl != null && (
                      <p className="mt-1 text-xs text-gray-400">
                        ≈ {formatCurrency(selectedResult.gain_brl, 'BRL', 2)} na cotação atual
                      </p>
                    )}
                  </div>
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                      Rentabilidade no período
                    </p>
                    <p className="mt-1 text-2xl font-bold text-primary-600 dark:text-primary-400">
                      {formatPercent(selectedResult.effective_pct)}
                    </p>
                    <p className="mt-1 text-xs text-gray-400">
                      {selectedResult.daily_accrual ? 'Capitalização diária' : 'Juros simples até o vencimento'}
                    </p>
                  </div>
                </div>
              )}

              <div className={cn('space-y-2', loadingCompare && compare && 'opacity-60 transition-opacity')}>
                <p className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-gray-500 dark:text-gray-400">
                  <TrendingUp className="h-3.5 w-3.5" />
                  Quanto cada opção renderia em {periodLabel} — clique para simular
                </p>
                {compare?.items.map(item => {
                  const selected = item.instrument_id === instrument?.id
                  const width = maxGain > 0 ? Math.max((item.gain / maxGain) * 100, 2) : 0
                  return (
                    <button
                      key={item.instrument_id}
                      onClick={() => setInstrumentId(item.instrument_id)}
                      className={cn(
                        'flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-all',
                        selected
                          ? 'border-primary-500 bg-primary-50 ring-1 ring-primary-500 dark:bg-primary-900/30'
                          : 'border-gray-200 hover:border-primary-300 hover:bg-gray-50 dark:border-gray-700 dark:hover:bg-gray-900/40'
                      )}
                    >
                      <span className="w-56 shrink-0 truncate text-sm font-medium text-gray-900 dark:text-white">
                        {item.instrument_name}
                      </span>
                      <span className="h-3 flex-1 overflow-hidden rounded-full bg-gray-100 dark:bg-gray-700">
                        <span
                          className={cn(
                            'block h-full rounded-full transition-all duration-500',
                            selected ? 'bg-primary-600' : 'bg-primary-400 dark:bg-primary-500'
                          )}
                          style={{ width: `${width}%` }}
                        />
                      </span>
                      <span className="w-32 shrink-0 text-right">
                        <span className="block text-sm font-semibold text-gray-900 dark:text-white">
                          +{formatCurrency(item.gain, profile.currency, 2)}
                        </span>
                        <span className="block text-xs text-gray-500 dark:text-gray-400">
                          {formatPercent(item.effective_pct)}
                        </span>
                      </span>
                    </button>
                  )
                })}
              </div>

              <p className="text-xs text-gray-500 dark:text-gray-400">
                Estimativa sem taxas, impostos e variação cambial. O valor em BRL usa a cotação atual.
              </p>
            </CardContent>
          </Card>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap gap-2">
              {FILTERS.map(f => (
                <button
                  key={f.key}
                  onClick={() => setFilter(f.key)}
                  className={cn(
                    'rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors',
                    filter === f.key
                      ? 'border-primary-600 bg-primary-600 text-white'
                      : 'border-gray-200 bg-white text-gray-600 hover:border-primary-300 hover:text-primary-700 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-300 dark:hover:border-primary-700 dark:hover:text-primary-300'
                  )}
                >
                  {f.label}
                </button>
              ))}
            </div>
            <div className="w-full sm:w-56">
              <Select
                value={sortBy}
                onChange={setSortBy}
                options={[
                  { value: 'yield_desc', label: 'Maior rendimento primeiro' },
                  { value: 'yield_asc', label: 'Menor rendimento primeiro' },
                  { value: 'liquidez', label: 'Maior liquidez primeiro' },
                ]}
                aria-label="Ordenar opções"
              />
            </div>
          </div>

          {visibleInstruments.length === 0 && (
            <Card>
              <CardContent className="py-10 text-center text-sm text-gray-500 dark:text-gray-400">
                Nenhuma opção com esse nível de risco nesta moeda.
              </CardContent>
            </Card>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            {visibleInstruments.map(item => {
              const risk = RISK_BADGE[item.risk] || RISK_BADGE.baixo
              const selected = item.id === instrument?.id
              const gain = compare?.items.find(i => i.instrument_id === item.id)
              return (
                <Card
                  key={item.id}
                  variant="hover"
                  onClick={() => setInstrumentId(item.id)}
                  className={cn(
                    'cursor-pointer transition-all',
                    selected && 'border-primary-500 ring-1 ring-primary-500'
                  )}
                >
                  <CardHeader className="mb-3">
                    <CardTitle className="flex flex-wrap items-start justify-between gap-2 text-base">
                      <span className="flex items-center gap-2">
                        {item.name}
                      </span>
                      <Badge variant={risk.variant}>
                        <ShieldCheck className="h-3.5 w-3.5" />
                        {risk.label}
                      </Badge>
                    </CardTitle>
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="outline">{item.kind}</Badge>
                      {selected && <Badge variant="info">Simulando</Badge>}
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex items-end justify-between gap-3">
                      <div>
                        <p className="text-3xl font-bold text-primary-600 dark:text-primary-400">
                          {formatNumber(item.reference_yield_pct, 2)}%
                        </p>
                        <p className="text-xs text-gray-500 dark:text-gray-400">ao ano · {item.yield_basis}</p>
                      </div>
                      {gain && (
                        <div className="text-right">
                          <p className="text-sm font-semibold text-success-600 dark:text-success-400">
                            +{formatCurrency(gain.gain, profile.currency, 2)}
                          </p>
                          <p className="text-xs text-gray-400">em {periodLabel}</p>
                        </div>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="default">
                        <Clock className="h-3.5 w-3.5" />
                        {item.liquidity}
                      </Badge>
                      <Badge variant="default">
                        <Coins className="h-3.5 w-3.5" />
                        {item.daily_accrual ? 'Rende diariamente' : 'Rende no vencimento'}
                      </Badge>
                    </div>
                    <dl className="space-y-1.5 text-sm">
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Emissor</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.issuer}</dd>
                      </div>
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Mínimo</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.minimum}</dd>
                      </div>
                      <div className="flex items-start justify-between gap-4">
                        <dt className="flex shrink-0 items-center gap-1 text-gray-500 dark:text-gray-400">
                          <MapPin className="h-3.5 w-3.5" />
                          Onde investir
                        </dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.where}</dd>
                      </div>
                    </dl>
                    <p className="text-xs text-gray-500 dark:text-gray-400">{item.notes}</p>
                  </CardContent>
                </Card>
              )
            })}
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-warning-500" />
                Avisos importantes
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="list-disc space-y-2 pl-5 text-xs text-gray-500 dark:text-gray-400">
                <li>
                  Página informativa, não é recomendação de investimento. Rendimentos são referências
                  atuais e mudam com a economia.
                </li>
                <li>
                  Opções marcadas como <strong>risco moderado</strong> são renda variável (ações, ETFs e FIIs):
                  o preço oscila e você pode perder parte do capital. Risco zero e baixo risco não têm
                  volatilidade de preço relevante, mas rendem menos.
                </li>
                <li>
                  Invista em moeda estrangeira só se você tem exposição àquela moeda: a variação
                  cambial costuma superar o rendimento do título.
                </li>
                <li>
                  Títulos de outros países exigem corretora internacional ou banco local. Verifique
                  residência, impostos e repatriamento.
                </li>
              </ul>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}
