import { useCallback, useEffect, useState } from 'react'
import { BadgeCheck, Database, ShieldCheck } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { api, type OpportunitiesResponse, type OpportunityItem } from '@/lib/api'
import { formatCurrency } from '@/lib/utils'
import { cn } from '@/lib/utils'

const CURRENCIES = [
  { value: 'USD', label: 'USD · Dólar' },
  { value: 'EUR', label: 'EUR · Euro' },
  { value: 'BRL', label: 'BRL · Real' },
  { value: 'GBP', label: 'GBP · Libra' },
]

const HORIZONS = [
  { value: '30', label: '30 dias' },
  { value: '90', label: '90 dias' },
  { value: '180', label: '180 dias' },
  { value: '365', label: '1 ano' },
]

const RISK_LABEL: Record<string, string> = {
  zero: 'Risco zero',
  baixo: 'Baixo risco',
}

function AssetCard({ item, currency, horizon }: { item: OpportunityItem; currency: string; horizon: number }) {
  return (
    <Card className={cn(item.best && 'border-primary-500 ring-1 ring-primary-500/40')}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2 text-base">
          <span>{item.name}</span>
          {item.best && (
            <Badge variant="success">
              <BadgeCheck className="mr-1 h-3.5 w-3.5" />
              Melhor opção agora
            </Badge>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-sm text-gray-500 dark:text-gray-400">
          {item.issuer} · {item.kind}
        </p>
        <div className="flex flex-wrap gap-2">
          <Badge variant={item.risk === 'zero' ? 'success' : 'warning'}>
            <ShieldCheck className="mr-1 h-3.5 w-3.5" />
            {RISK_LABEL[item.risk] || item.risk}
          </Badge>
          <Badge variant="outline">Liquidez: {item.liquidity}</Badge>
          <Badge variant="info">{item.yield_pct.toFixed(2)}% ao ano</Badge>
        </div>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Preço da cota</p>
            <p className="font-mono font-medium text-gray-900 dark:text-white">
              {item.unit_price != null ? formatCurrency(item.unit_price, currency, 2) : item.unit_note}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Projeção em {horizon} dias</p>
            <p className="font-mono font-medium text-gray-900 dark:text-white">
              {formatCurrency(item.projected_value, currency, 2)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Lucro estimado</p>
            <p className="font-mono font-medium text-success-600 dark:text-success-400">
              +{formatCurrency(item.projected_profit, currency, 2)} ({item.projected_pct.toFixed(2)}%)
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Amostras coletadas</p>
            <p className="flex items-center gap-1 font-mono font-medium text-gray-900 dark:text-white">
              <Database className="h-3.5 w-3.5 text-gray-400" />
              {item.quotes_collected}
            </p>
          </div>
        </div>
        <p className="text-xs text-gray-400 dark:text-gray-500">
          Fonte: {item.source}
          {item.uses_collected_data ? ' · Projeção ajustada com o histórico coletado' : ''}
        </p>
      </CardContent>
    </Card>
  )
}

export function Opportunities() {
  const [currency, setCurrency] = useState('USD')
  const [horizon, setHorizon] = useState('30')
  const [amount, setAmount] = useState('100')
  const [data, setData] = useState<OpportunitiesResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    const value = parseFloat(amount.replace(',', '.'))
    if (!value || value <= 0) return
    setLoading(true)
    try {
      const res = await api.getOpportunities(currency, Number(horizon), value)
      setData(res)
      setError(null)
    } catch {
      setError('Não foi possível carregar as oportunidades. Tente novamente.')
      setData(null)
    } finally {
      setLoading(false)
    }
  }, [currency, horizon, amount])

  useEffect(() => {
    const t = setTimeout(load, 350)
    return () => clearTimeout(t)
  }, [load])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Oportunidades de Baixo Risco</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Ativos baratos por moeda, com projeção de compra e venda.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <Select label="Moeda" value={currency} onChange={setCurrency} options={CURRENCIES} />
        <Select label="Prazo da venda" value={horizon} onChange={setHorizon} options={HORIZONS} />
        <Input
          label="Valor a investir"
          type="number"
          min="0"
          step="any"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
      </div>

      {error && <p className="text-sm text-danger-600 dark:text-danger-400">{error}</p>}
      {loading && <p className="text-sm text-gray-500 dark:text-gray-400">Calculando…</p>}

      {data && !loading && (
        <>
          <div className="grid gap-4 lg:grid-cols-2">
            {data.items.map((item) => (
              <AssetCard key={item.id} item={item} currency={data.currency} horizon={data.horizon_days} />
            ))}
          </div>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            Preços coletados a cada 15 minutos e armazenados no banco local. {data.disclaimer}
          </p>
        </>
      )}
    </div>
  )
}
