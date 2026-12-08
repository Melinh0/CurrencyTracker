import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Moon, Sun, Save, RotateCcw } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Button } from '@/components/ui/Button'
import { api } from '@/lib/api'
import { useSettings, applyDarkMode, DEFAULT_SETTINGS, type AppSettings } from '@/lib/settings'
import { cn } from '@/lib/utils'

const RANGE_OPTIONS = [
  { value: '7', label: '7 dias' },
  { value: '30', label: '30 dias' },
  { value: '90', label: '90 dias' },
  { value: '180', label: '180 dias' },
  { value: '365', label: '1 ano' },
]

const REFRESH_OPTIONS = [
  { value: '0', label: 'Desligada' },
  { value: '30', label: 'A cada 30 segundos' },
  { value: '60', label: 'A cada 1 minuto' },
  { value: '300', label: 'A cada 5 minutos' },
]

function Toggle({
  checked,
  onChange,
  label,
  description,
}: {
  checked: boolean
  onChange: (v: boolean) => void
  label: string
  description?: string
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="flex w-full items-center justify-between gap-4 rounded-lg border border-gray-200 px-4 py-3 text-left transition-colors hover:bg-gray-50 dark:border-gray-700 dark:hover:bg-gray-800/60"
    >
      <span>
        <span className="block text-sm font-medium text-gray-900 dark:text-white">{label}</span>
        {description && (
          <span className="mt-0.5 block text-xs text-gray-500 dark:text-gray-400">{description}</span>
        )}
      </span>
      <span
        className={cn(
          'relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors',
          checked ? 'bg-primary-600' : 'bg-gray-300 dark:bg-gray-600'
        )}
      >
        <span
          className={cn(
            'inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform',
            checked ? 'translate-x-6' : 'translate-x-1'
          )}
        />
      </span>
    </button>
  )
}

export function Settings() {
  const [settings, updateSettings] = useSettings()
  const [quotes, setQuotes] = useState<string[]>(['USD'])
  const [savedFlash, setSavedFlash] = useState(false)
  const navigate = useNavigate()

  // Carrega a lista de moedas disponíveis para a configuração padrão
  useState(() => {
    api.getLatestRates('BRL')
      .then(rates => setQuotes(rates.map(r => r.quote)))
      .catch(() => {})
  })

  const update = (patch: Partial<AppSettings>) => {
    const next = updateSettings(patch)
    if (patch.darkMode !== undefined) applyDarkMode(next.darkMode)
    setSavedFlash(true)
    setTimeout(() => setSavedFlash(false), 2000)
  }

  const reset = () => {
    const next = updateSettings({ ...DEFAULT_SETTINGS })
    applyDarkMode(next.darkMode)
    setSavedFlash(true)
    setTimeout(() => setSavedFlash(false), 2000)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Configurações</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Personalize a experiência do CurrencyTracker. As preferências são salvas neste navegador.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {savedFlash && (
            <span className="flex items-center gap-1 text-sm text-success-600 dark:text-success-400">
              <Save className="h-4 w-4" /> Salvo
            </span>
          )}
          <Button variant="secondary" size="sm" onClick={reset}>
            <RotateCcw className="h-4 w-4" />
            Restaurar padrões
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Aparência</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-300">Tema</p>
              <div className="flex gap-2">
                <Button
                  variant={!settings.darkMode ? 'primary' : 'secondary'}
                  size="sm"
                  onClick={() => update({ darkMode: false })}
                >
                  <Sun className="h-4 w-4" /> Claro
                </Button>
                <Button
                  variant={settings.darkMode ? 'primary' : 'secondary'}
                  size="sm"
                  onClick={() => update({ darkMode: true })}
                >
                  <Moon className="h-4 w-4" /> Escuro
                </Button>
              </div>
            </div>
            <Toggle
              checked={settings.showBollinger}
              onChange={(v) => update({ showBollinger: v })}
              label="Bandas de Bollinger nos gráficos"
              description="Exibe média móvel de 20 períodos e bandas superior/inferior (2 desvios)"
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Visão Geral</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Select
              label="Moeda padrão"
              value={settings.defaultQuote}
              onChange={(v) => update({ defaultQuote: v })}
              options={quotes.map(q => ({ value: q, label: q }))}
            />
            <Select
              label="Período padrão do gráfico"
              value={settings.defaultRange}
              onChange={(v) => update({ defaultRange: v })}
              options={RANGE_OPTIONS}
            />
            <Select
              label="Atualização automática"
              value={String(settings.autoRefreshSeconds)}
              onChange={(v) => update({ autoRefreshSeconds: Number(v) })}
              options={REFRESH_OPTIONS}
            />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Atalhos</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" onClick={() => navigate('/')}>
            Ir para Visão Geral
          </Button>
          <Button variant="secondary" size="sm" onClick={() => navigate('/alerts')}>
            Gerenciar alertas
          </Button>
          <Button variant="secondary" size="sm" onClick={() => navigate('/predictions')}>
            Ver previsões
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
