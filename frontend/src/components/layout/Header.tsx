import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Menu, X, Bell, Sun, Moon, ChevronDown, User, Settings } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { api, type AlertResponse } from '@/lib/api'
import { useSettings, applyDarkMode } from '@/lib/settings'
import { cn, formatRelativeTime } from '@/lib/utils'

const navigation = [
  { name: 'Visão Geral', href: '/', icon: 'Home' },
  { name: 'Comparação', href: '/comparison', icon: 'BarChart2' },
  { name: 'Previsões', href: '/predictions', icon: 'TrendingUp' },
  { name: 'Correlação', href: '/correlation', icon: 'GitBranch' },
  { name: 'Alertas', href: '/alerts', icon: 'Bell' },
]

const CONDITION_LABELS: Record<string, string> = {
  above: 'acima de',
  below: 'abaixo de',
  change_pct: 'variação de',
  volatility: 'volatilidade de',
}

export function Header() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [alertsOpen, setAlertsOpen] = useState(false)
  const [alerts, setAlerts] = useState<AlertResponse[]>([])
  const [settings, updateSettings] = useSettings()
  const location = useLocation()
  const navigate = useNavigate()

  const darkMode = settings.darkMode

  const toggleDarkMode = () => {
    const next = !darkMode
    applyDarkMode(next)
    updateSettings({ darkMode: next })
  }

  // Busca alertas para o sino (ao montar e a cada 60s)
  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const data = await api.getAlerts()
        if (active) setAlerts(data)
      } catch (err) {
        console.error('Failed to fetch alerts:', err)
      }
    }
    load()
    const id = setInterval(load, 60000)
    return () => {
      active = false
      clearInterval(id)
    }
  }, [])

  const activeAlerts = alerts.filter(a => a.is_active)

  return (
    <header className="sticky top-0 z-40 w-full border-b border-gray-200 bg-white/80 backdrop-blur-lg dark:border-gray-700 dark:bg-gray-900/80">
      <div className="mx-auto flex h-16 max-w-screen-2xl items-center justify-between px-4 sm:px-6 lg:px-8">

        <div className="flex items-center gap-8">
          <Link to="/" className="flex items-center gap-2" aria-label="CurrencyTracker Home">
            <svg className="h-8 w-8 text-primary-600" viewBox="0 0 32 32" fill="none" aria-hidden="true">
              <circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="2" />
              <path d="M16 8v16M8 16h16" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            <span className="font-bold text-xl text-gray-900 dark:text-white">CurrencyTracker</span>
          </Link>

          <nav className="hidden md:flex items-center gap-1" aria-label="Main navigation">
            {navigation.map((item) => {
              const isActive = location.pathname === item.href ||
                (item.href !== '/' && location.pathname.startsWith(item.href))
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={cn(
                    'px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary-50 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-white'
                  )}
                  aria-current={isActive ? 'page' : undefined}
                >
                  {item.name}
                </Link>
              )
            })}
          </nav>
        </div>


        <div className="flex items-center gap-2">

          <Button
            variant="ghost"
            size="sm"
            onClick={toggleDarkMode}
            aria-label={darkMode ? 'Alternar para modo claro' : 'Alternar para modo escuro'}
            title={darkMode ? 'Modo claro' : 'Modo escuro'}
          >
            {darkMode ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
          </Button>

          {/* Sino de alertas com dados reais */}
          <div className="relative">
            <Button
              variant="ghost"
              size="sm"
              aria-label={`Alertas${activeAlerts.length ? ` (${activeAlerts.length} ativos)` : ''}`}
              aria-expanded={alertsOpen}
              onClick={() => setAlertsOpen(!alertsOpen)}
            >
              <Bell className="h-5 w-5" />
              {activeAlerts.length > 0 && (
                <span className="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-danger-500 px-1 text-[10px] font-bold text-white">
                  {activeAlerts.length}
                </span>
              )}
            </Button>

            {alertsOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setAlertsOpen(false)}
                  aria-hidden="true"
                />
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-gray-200 bg-white py-2 shadow-lg dark:border-gray-700 dark:bg-gray-800 animate-slide-down">
                  <div className="flex items-center justify-between px-4 py-2 border-b border-gray-100 dark:border-gray-700">
                    <p className="text-sm font-semibold text-gray-900 dark:text-white">Alertas</p>
                    <Badge variant={activeAlerts.length ? 'danger' : 'default'}>
                      {activeAlerts.length} ativos
                    </Badge>
                  </div>
                  <div className="max-h-72 overflow-y-auto">
                    {alerts.length === 0 ? (
                      <p className="px-4 py-6 text-center text-sm text-gray-500 dark:text-gray-400">
                        Nenhum alerta configurado
                      </p>
                    ) : (
                      alerts.slice(0, 8).map((alert) => (
                        <button
                          key={alert.id}
                          className="flex w-full items-start gap-3 px-4 py-2.5 text-left hover:bg-gray-50 dark:hover:bg-gray-700/60"
                          onClick={() => {
                            setAlertsOpen(false)
                            navigate('/alerts')
                          }}
                        >
                          <span className={cn(
                            'mt-1.5 h-2 w-2 shrink-0 rounded-full',
                            alert.is_active ? 'bg-danger-500' : 'bg-gray-300 dark:bg-gray-600'
                          )} />
                          <span className="min-w-0">
                            <span className="block truncate text-sm font-medium text-gray-900 dark:text-white">
                              {alert.name}
                            </span>
                            <span className="block text-xs text-gray-500 dark:text-gray-400">
                              {alert.base_currency}/{alert.quote_currency} {CONDITION_LABELS[alert.condition_type] || alert.condition_type} {Number(alert.threshold_value).toFixed(4)}
                              {alert.last_triggered ? ` · disparou ${formatRelativeTime(alert.last_triggered)}` : ''}
                            </span>
                          </span>
                        </button>
                      ))
                    )}
                  </div>
                  <div className="border-t border-gray-100 dark:border-gray-700">
                    <Link
                      to="/alerts"
                      className="block px-4 py-2.5 text-center text-sm font-medium text-primary-600 hover:bg-gray-50 dark:text-primary-400 dark:hover:bg-gray-700/60"
                      onClick={() => setAlertsOpen(false)}
                    >
                      Ver todos os alertas
                    </Link>
                  </div>
                </div>
              </>
            )}
          </div>

          <div className="relative">
            <button
              onClick={() => setUserMenuOpen(!userMenuOpen)}
              className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800"
              aria-expanded={userMenuOpen}
              aria-haspopup="true"
            >
              <div className="h-8 w-8 rounded-full bg-primary-100 dark:bg-primary-900/40 flex items-center justify-center">
                <User className="h-5 w-5 text-primary-600 dark:text-primary-400" />
              </div>
              <span className="hidden sm:block">Usuário</span>
              <ChevronDown className="h-4 w-4" />
            </button>

            {userMenuOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setUserMenuOpen(false)}
                  aria-hidden="true"
                />
                <div className="absolute right-0 mt-2 w-48 rounded-xl border border-gray-200 bg-white py-2 shadow-lg dark:border-gray-700 dark:bg-gray-800 animate-slide-down">
                  <div className="px-4 py-2 border-b border-gray-100 dark:border-gray-700">
                    <p className="text-sm font-medium text-gray-900 dark:text-white">Usuário Demo</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">demo@currencytracker.com</p>
                  </div>
                  <Link
                    to="/settings"
                    className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700"
                    onClick={() => setUserMenuOpen(false)}
                  >
                    <Settings className="h-4 w-4" />
                    Configurações
                  </Link>
                </div>
              </>
            )}
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label={mobileMenuOpen ? 'Fechar menu' : 'Abrir menu'}
            aria-expanded={mobileMenuOpen}
            className="md:hidden"
          >
            {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </Button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-200 bg-white py-4 dark:border-gray-700 dark:bg-gray-900 animate-slide-down">
          <nav className="mx-auto max-w-screen-2xl px-4" aria-label="Mobile navigation">
            <div className="flex items-center justify-between mb-4">
              <Button
                variant="ghost"
                size="sm"
                onClick={toggleDarkMode}
                aria-label={darkMode ? 'Alternar para modo claro' : 'Alternar para modo escuro'}
              >
                {darkMode ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
                <span>{darkMode ? 'Modo Claro' : 'Modo Escuro'}</span>
              </Button>
            </div>
            <ul className="space-y-1" role="list">
              {navigation.map((item) => {
                const isActive = location.pathname === item.href ||
                  (item.href !== '/' && location.pathname.startsWith(item.href))
                return (
                  <li key={item.name}>
                    <Link
                      to={item.href}
                      onClick={() => setMobileMenuOpen(false)}
                      className={cn(
                        'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                        isActive
                          ? 'bg-primary-50 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400'
                          : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-white'
                      )}
                      aria-current={isActive ? 'page' : undefined}
                    >
                      {item.name}
                    </Link>
                  </li>
                )
              })}
              <li>
                <Link
                  to="/settings"
                  onClick={() => setMobileMenuOpen(false)}
                  className={cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                    location.pathname === '/settings'
                      ? 'bg-primary-50 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-white'
                  )}
                >
                  Configurações
                </Link>
              </li>
            </ul>
          </nav>
        </div>
      )}
    </header>
  )
}
