import { useEffect, useState } from 'react'

/**
 * Observa a classe 'dark' no <html> e retorna se o tema escuro está ativo
 */
export function useIsDark(): boolean {
  const [isDark, setIsDark] = useState(
    () => typeof document !== 'undefined' && document.documentElement.classList.contains('dark')
  )

  useEffect(() => {
    const observer = new MutationObserver(() => {
      setIsDark(document.documentElement.classList.contains('dark'))
    })
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
    return () => observer.disconnect()
  }, [])

  return isDark
}

export interface ChartTheme {
  grid: string
  tick: string
  axis: string
  tooltipBg: string
  tooltipBorder: string
  tooltipText: string
  dotFill: string
  refLine: string
}

/** Cores dos gráficos adaptadas ao tema atual */
export function chartTheme(isDark: boolean): ChartTheme {
  return {
    grid: isDark ? '#374151' : '#e5e7eb',
    tick: isDark ? '#9ca3af' : '#6b7280',
    axis: isDark ? '#4b5563' : '#e5e7eb',
    tooltipBg: isDark ? '#1f2937' : '#ffffff',
    tooltipBorder: isDark ? '#4b5563' : '#e5e7eb',
    tooltipText: isDark ? '#f9fafb' : '#111827',
    dotFill: isDark ? '#1f2937' : '#ffffff',
    refLine: '#9ca3af',
  }
}
