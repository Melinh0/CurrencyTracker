import { useEffect, useMemo, useState } from 'react'
import { ShieldCheck, PiggyBank, Clock, Coins, Info } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { api, type ExchangeRateLatest } from '@/lib/api'
import {
  INVESTMENT_PROFILES,
  getInvestmentProfile,
  simulateInstrument,
  type PassiveInstrument,
} from '@/lib/investments'
import { formatCurrency, formatPercent, cn } from '@/lib/utils'

const RISK_BADGE: Record<string, { variant: 'success' | 'warning'; label: string }> = {
  zero: { variant: 'success', label: 'Risco zero' },
  baixo: { variant: 'warning', label: 'Baixo risco' },
}

export function Investments() {
  const [currency, setCurrency] = useState('BRL')
  const [instrumentId, setInstrumentId] = useState<string>('')
  const [amount, setAmount] = useState<number>(10000)
  const [days, setDays] = useState<number>(30)
  const [rates, setRates] = useState<ExchangeRateLatest[]>([])

  const profile = useMemo(() => getInvestmentProfile(currency), [currency])

  useEffect(() => {
    setInstrumentId(profile.instruments[0]?.id || '')
  }, [profile])

  useEffect(() => {
    api.getLatestRates('BRL')
      .then(setRates)
      .catch(() => {})
  }, [])

  const instrument: PassiveInstrument | undefined =
    profile.instruments.find(i => i.id === instrumentId) || profile.instruments[0]

  const simulation = instrument ? simulateInstrument(instrument, amount, days) : null

  const toBrl = (value: number): number | null => {
    if (currency === 'BRL') return value
    const row = rates.find(r => r.quote === currency)
    return row ? value * row.rate : null
  }

  const brlValue = simulation ? toBrl(simulation.finalValue) : null
  const brlGain = simulation ? toBrl(simulation.gain) : null

  const periods = [7, 30, 90, 180, 365]

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-gray-900 dark:text-white">
            <PiggyBank className="h-6 w-6 text-primary-600" />
            Renda Passiva em Outras Moedas
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-gray-500 dark:text-gray-400">
            Onde aplicar em cada moeda com risco zero ou baixo risco e liquidez curta —
            incluindo equivalentes a CDB/CDI em outras moedas. Os rendimentos são{' '}
            <strong>referências históricas</strong> para comparação e devem ser confirmados
            na sua corretora ou banco antes de investir.
          </p>
        </div>
        <Select
          value={currency}
          onChange={setCurrency}
          options={INVESTMENT_PROFILES.map(p => ({
            value: p.currency,
            label: `${p.currency} · ${p.currencyName}`,
          }))}
          className="w-full lg:w-64"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            <span>{profile.currency} · {profile.currencyName}</span>
            <Badge variant="success">
              <ShieldCheck className="mr-1 h-3.5 w-3.5" />
              {profile.riskFreeRateName}: {formatPercent(profile.riskFreeReferencePct)} a.a.
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-sm text-gray-700 dark:text-gray-300">{profile.summary}</p>
          <p className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
            <ShieldCheck className="h-3.5 w-3.5" />
            Proteção a depósito: {profile.depositGuarantee}
          </p>
        </CardContent>
      </Card>

      {/* Simulador */}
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
                label: `${i.name} (${formatPercent(i.referenceYieldPct)} a.a.)`,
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
            {periods.map(p => (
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

          {instrument && simulation && (
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                <p className="text-sm text-gray-500 dark:text-gray-400">Valor estimado no final</p>
                <p className="mt-1 text-2xl font-bold text-gray-900 dark:text-white">
                  {formatCurrency(simulation.finalValue, profile.currency, 2)}
                </p>
                {brlValue !== null && (
                  <p className="mt-1 text-xs text-gray-400">
                    ≈ {formatCurrency(brlValue, 'BRL', 2)} (taxa atual)
                  </p>
                )}
              </div>
              <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                <p className="text-sm text-gray-500 dark:text-gray-400">Ganho estimado</p>
                <p className={cn(
                  'mt-1 text-2xl font-bold',
                  simulation.gain >= 0 ? 'text-success-600 dark:text-success-400' : 'text-danger-600 dark:text-danger-400'
                )}>
                  {formatCurrency(simulation.gain, profile.currency, 2)}
                </p>
                {brlGain !== null && (
                  <p className="mt-1 text-xs text-gray-400">
                    ≈ {formatCurrency(brlGain, 'BRL', 2)} (taxa atual)
                  </p>
                )}
              </div>
              <div className="rounded-xl border border-gray-200 p-4 dark:border-gray-700">
                <p className="text-sm text-gray-500 dark:text-gray-400">Rentabilidade no período</p>
                <p className="mt-1 text-2xl font-bold text-primary-600 dark:text-primary-400">
                  {formatPercent(simulation.effectivePct)}
                </p>
                <p className="mt-1 text-xs text-gray-400">
                  {instrument.dailyAccrual ? 'Capitalização diária' : 'Juros simples até o vencimento'}
                </p>
              </div>
            </div>
          )}

          <p className="flex items-start gap-1.5 text-xs text-gray-500 dark:text-gray-400">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Estimativa baseada no rendimento de referência do título, sem considerar taxas, impostos
            (IR/IOF) e variação cambial. O valor em BRL usa a cotação atual e pode mudar a qualquer momento.
          </p>
        </CardContent>
      </Card>

      {/* Lista de instrumentos */}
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
                    {formatPercent(item.referenceYieldPct)} a.a.
                  </Badge>
                  <Badge variant="default">
                    <Clock className="mr-1 h-3.5 w-3.5" />
                    {item.liquidity}
                  </Badge>
                  <Badge variant="default">
                    {item.dailyAccrual ? 'Rende diariamente' : 'Rende no vencimento'}
                  </Badge>
                </div>
                <dl className="space-y-1.5 text-sm">
                  <div className="flex justify-between gap-4">
                    <dt className="text-gray-500 dark:text-gray-400">Emissor</dt>
                    <dd className="text-right font-medium text-gray-900 dark:text-white">{item.issuer}</dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-gray-500 dark:text-gray-400">Rendimento</dt>
                    <dd className="text-right font-medium text-gray-900 dark:text-white">{item.yieldBasis}</dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-gray-500 dark:text-gray-400">Mínimo</dt>
                    <dd className="text-right font-medium text-gray-900 dark:text-white">{item.minimum}</dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-gray-500 dark:text-gray-400">Acesso</dt>
                    <dd className="text-right font-medium text-gray-900 dark:text-white">{item.residency}</dd>
                  </div>
                </dl>
                <p className="text-xs text-gray-500 dark:text-gray-400">{item.notes}</p>
              </CardContent>
            </Card>
          )
        })}
      </div>

      <Card>
        <CardContent className="space-y-2 text-xs text-gray-500 dark:text-gray-400">
          <p className="flex items-start gap-1.5">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Esta página é informativa e <strong>não é recomendação de investimento</strong>.
            Rendimentos de referência representam médias históricas recentes e mudam com os juros
            de cada país. Invista em moeda estrangeira somente se você tem ou pretende ter
            {''}exposição àquela moeda — a valorização/desvalorização cambial costuma superar o
            rendimento do título.
          </p>
          <p>
            Para investir em títulos de outros países normalmente é necessária uma conta em
            corretora internacional ou banco local do país; verifique residência, impostos e
            regras de repatriamento antes de aplicar.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}