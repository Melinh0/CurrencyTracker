import { useEffect, useState } from 'react'

/**
 * Configurações da aplicação persistidas em localStorage
 */
export interface AppSettings {
  darkMode: boolean
  defaultQuote: string
  defaultRange: string
  /** intervalo de atualização automática em segundos (0 = desligado) */
  autoRefreshSeconds: number
  showBollinger: boolean
}

const KEY = 'ct-settings'

export const DEFAULT_SETTINGS: AppSettings = {
  darkMode: false,
  defaultQuote: 'USD',
  defaultRange: '30',
  autoRefreshSeconds: 60,
  showBollinger: true,
}

export function loadSettings(): AppSettings {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return { ...DEFAULT_SETTINGS }
    return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) }
  } catch {
    return { ...DEFAULT_SETTINGS }
  }
}

export function saveSettings(patch: Partial<AppSettings>): AppSettings {
  const next = { ...loadSettings(), ...patch }
  localStorage.setItem(KEY, JSON.stringify(next))
  window.dispatchEvent(new Event('ct-settings-changed'))
  return next
}

/** Aplica o tema escuro no <html> */
export function applyDarkMode(dark: boolean) {
  document.documentElement.classList.toggle('dark', dark)
}

/** Inicializa o tema a partir das configurações salvas ou da preferência do sistema */
export function initTheme() {
  const saved = localStorage.getItem(KEY)
  let dark = false
  if (saved) {
    try {
      dark = JSON.parse(saved).darkMode === true
    } catch {
      dark = window.matchMedia('(prefers-color-scheme: dark)').matches
    }
  } else {
    dark = window.matchMedia('(prefers-color-scheme: dark)').matches
  }
  applyDarkMode(dark)
  return dark
}

export function useSettings(): [AppSettings, (patch: Partial<AppSettings>) => AppSettings] {
  const [settings, setSettings] = useState<AppSettings>(loadSettings)

  useEffect(() => {
    const onChange = () => setSettings(loadSettings())
    window.addEventListener('ct-settings-changed', onChange)
    return () => window.removeEventListener('ct-settings-changed', onChange)
  }, [])

  return [settings, saveSettings]
}
