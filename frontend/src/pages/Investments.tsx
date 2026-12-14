import { useEffect, useMemo, useState } from 'react'
import { ShieldCheck, PiggyBank, Clock, Coins, Info, AlertTriangle } from 'lucide-react'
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
  type SimulationResult,
} from '@/lib/api'
import { formatCurrency, formatPercent, cn } from '@/lib/utils'

const RISK_BADGE: Record<string, { variant: 'success' | 'warning'; label: string }> = {
  zero: { variant: 'success', label: 'Risco zero' },
  baixo: { variant: 'warning', label: 'Baixo risco' },
}

const PERIODS = [7, 30, 90, 180, 365]

export function Investments() {
  const [summaries, setSummaries] = useState<InvestmentSummary[]>([])
  const [currency, setCurrency] = useState('BRL')
  const [profile, setProfile] = useState<CurrencyInvestmentProfile | null>(null)
  const [instrumentId, setInstrumentId] = useState<string>('')
  const [amount, setAmount] = useState<number>(10000)
  const [days, setDays] = useState<number>(30)
  const [simulation, setSimulation] = useState<SimulationResult | null>(null)
  const [loading, setLoading] = useState(true)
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
    setLoading(true)
    api.getInvestmentProfile(currency)
      .then(p => {
        if (!active) return
        setProfile(p)
        setInstrumentId(p.instruments[0]?.id || '')
        setSimulation(null)
        setError(null)
      })
      .catch(() => active && setError('Não foi possível carregar as opções desta moeda.'))
      .finally(() => active && setLoading(false))
    return () => {
      active = false
    }
  }, [currency])

  useEffect(() => {
    if (!profile || !instrumentId || !amount || amount <= 0) {
      setSimulation(null)
      return
    }
    let active = true
    const timer = setTimeout(() => {
      api.simulateInvestment({
        currency: profile.currency,
        instrument_id: instrumentId,
        amount,
        days,
      })
        .then(res => active && setSimulation(res))
        .catch(() => active && setSimulation(null))
    }, 250)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [profile, instrumentId, amount, days])

  const instrument: PassiveInstrument | undefined = useMemo(
    () => profile?.instruments.find(i => i.id === instrumentId) || profile?.instruments[0],
    [profile, instrumentId]
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-gray-900 dark:text-white">
            <PiggyBank className="h-6 w-6 text-primary-600" />
            Renda Passiva em Outras Moedas
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-gray-500 dark:text-gray-400">
            Onde aplicar em cada moeda com risco zero ou baixo risco e liquidez curta, incluindo
            equivalentes a CDB e CDI em outras moedas. Os rendimentos são referências históricas
            e devem ser confirmados na sua corretora ou banco antes de investir.
          </p>
        </div>
        <Select
          value={currency}
          onChange={setCurrency}
          options={(summaries.length ? summaries : [{ currency: 'BRL', currency_name: 'Real Brasileiro' } as InvestmentSummary]).map(s => ({
            value: s.currency,
            label: `${s.currency} · ${s.currency_name}`,
          }))}
          className="w-full lg:w-64"
        />
      </div>

      {error && (
        <div className="rounded-lg border border-danger-200 bg-danger-50 p-4 text-sm text-danger-600 dark:border-danger-800 dark:bg-danger-900/30 dark:text-danger-400">
          {error}
        </div>
      )}

      {loading && !profile && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-gray-400">Carregando opções...</CardContent>
        </Card>
      )}

      {profile && (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex flex-wrap items-center gap-3">
                <span>{profile.currency} · {profile.currency_name}</span>
                <Badge variant="success">
                  <ShieldCheck className="mr-1 h-3.5 w-3.5" />
                  {profile.risk_free_rate_name}: {formatPercent(profile.risk_free_reference_pct)} ao ano
                </Badge>
                {profile.rate_to_brl ? (
                  <Badge variant="default">
                    1 {profile.currency} = {formatCurrency(profile.rate_to_brl, 'BRL', 4)}
                  </Badge>
                ) : null}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-gray-700 dark:text-gray-300">{profile.summary}</p>
              <div className="flex items-start gap-2 rounded-lg bg-primary-50 p-3 text-sm text-primary-800 dark:bg-primary-900/30 dark:text-primary-200">
                <Info className="mt-0.5 h-4 w-4 shrink-0" />
                <span>
                  <strong>Como usar o que você já tem em carteira:</strong> {profile.wallet_note}
                </span>
              </div>
              <p className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
                <ShieldCheck className="h-3.5 w-3.5" />
                Proteção a depósito: {profile.deposit_guarantee}
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Simulador de renda passiva</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <Select
                  label="Investimento"
                  value={instrument?.id || ''}
                  onChange={setInstrumentId}
                  options={profile.instruments.map(i => ({
                    value: i.id,
                    label: `${i.name} (${formatPercent(i.reference_yield_pct)} ao ano)`,
                  }))}
                />
                <Input
                  label={`Valor aplicado (${profile.currency})`}
                  type="number"
                  min={0}
                  value={amount}
                  onChange={e => setAmount(Number(e.target.value))}
                />
                <Input
                  label="Prazo (dias)"
                  type="number"
                  min={1}
                  value={days}
                  onChange={e => setDays(Number(e.target.value))}
                />
              </div>

              <div className="flex flex-wrap gap-2">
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
              </div>

              {simulation && instrument && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-sm text-gray-500 dark:text-gray-400">Valor estimado no final</p>
                    <p className="mt-1 text-2xl font-bold text-gray-900 dark:text-white">
                      {formatCurrency(simulation.final_value, profile.currency, 2)}
                    </p>
                    {simulation.final_value_brl != null && (
                      <p className="mt-1 text-xs text-gray-400">
                        ≈ {formatCurrency(simulation.final_value_brl, 'BRL', 2)} na cotação atual
                      </p>
                    )}
                  </div>
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-sm text-gray-500 dark:text-gray-400">Ganho estimado</p>
                    <p className={cn(
                      'mt-1 text-2xl font-bold',
                      simulation.gain >= 0
                        ? 'text-success-600 dark:text-success-400'
                        : 'text-danger-600 dark:text-danger-400'
                    )}>
                      {formatCurrency(simulation.gain, profile.currency, 2)}
                    </p>
                    {simulation.gain_brl != null && (
                      <p className="mt-1 text-xs text-gray-400">
                        ≈ {formatCurrency(simulation.gain_brl, 'BRL', 2)} na cotação atual
                      </p>
                    )}
                  </div>
                  <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                    <p className="text-sm text-gray-500 dark:text-gray-400">Rentabilidade no período</p>
                    <p className="mt-1 text-2xl font-bold text-primary-600 dark:text-primary-400">
                      {formatPercent(simulation.effective_pct)}
                    </p>
                    <p className="mt-1 text-xs text-gray-400">
                      {instrument.daily_accrual
                        ? 'Capitalização diária'
                        : 'Juros simples até o vencimento'}
                    </p>
                  </div>
                </div>
              )}

              <p className="text-xs text-gray-500 dark:text-gray-400">
                Estimativa baseada no rendimento de referência do título, sem taxas, sem impostos
                (IR e IOF) e sem variação cambial. O valor em BRL usa a cotação atual e pode mudar
                a qualquer momento.
              </p>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {profile.instruments.map((item) => {
              const risk = RISK_BADGE[item.risk] || RISK_BADGE.baixo
              return (
                <Card key={item.id} variant="hover">
                  <CardHeader>
                    <CardTitle className="flex flex-wrap items-center justify-between gap-2">
                      <span>{item.name}</span>
                      <Badge variant={risk.variant}>
                        <ShieldCheck className="mr-1 h-3.5 w-3.5" />
                        {risk.label}
                      </Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="default">
                        <Coins className="mr-1 h-3.5 w-3.5" />
                        {formatPercent(item.reference_yield_pct)} ao ano
                      </Badge>
                      <Badge variant="default">
                        <Clock className="mr-1 h-3.5 w-3.5" />
                        {item.liquidity}
                      </Badge>
                      <Badge variant="default">
                        {item.daily_accrual ? 'Rende diariamente' : 'Rende no vencimento'}
                      </Badge>
                    </div>
                    <dl className="space-y-1.5 text-sm">
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Emissor</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.issuer}</dd>
                      </div>
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Rendimento</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.yield_basis}</dd>
                      </div>
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Mínimo</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.minimum}</dd>
                      </div>
                      <div className="flex justify-between gap-4">
                        <dt className="text-gray-500 dark:text-gray-400">Acesso</dt>
                        <dd className="text-right font-medium text-gray-900 dark:text-white">{item.access}</dd>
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
                  Esta página é informativa e não é recomendação de investimento.
                </li>
                <li>
                  Os rendimentos de referência são médias históricas recentes e mudam com os juros
                  de cada país.
                </li>
                <li>
                  Invista em moeda estrangeira somente se você tem ou pretende ter exposição
                  àquela moeda. A valorização ou desvalorização cambial costuma superar o rendimento
                  do título.
                </li>
                <li>
                  Para investir em títulos de outros países normalmente é necessária uma conta em
                  corretora internacional ou banco local do país. Verifique residência, impostos e
                  regras de repatriamento antes de aplicar.
                </li>
              </ul>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}