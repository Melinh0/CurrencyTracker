import { type ClassValue, clsx } from 'clsx'

/**
 * Combine class names using clsx
 */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs)
}

/**
 * Format currency based on locale and currency code
 */
export function formatCurrency(
  value: number,
  currency: string,
  decimals: number = 2
): string {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency,
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value)
}

/**
 * Format number with locale-specific formatting
 */
export function formatNumber(value: number, decimals: number = 2): string {
  return new Intl.NumberFormat('pt-BR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value)
}

/**
 * Format percentage with sign
 */
export function formatPercent(value: number, decimals: number = 2): string {
  const sign = value >= 0 ? '+' : ''
  return `${sign}${formatNumber(value, decimals)}%`
}

/**
 * Format date string to localized format
 */
export function formatDate(
  date: string | Date,
  pattern?: string
): string {
  const dateObj = date instanceof Date ? date : new Date(date)

  if (pattern) {
    // Simple pattern matching for common formats
    const day = String(dateObj.getDate()).padStart(2, '0')
    const month = String(dateObj.getMonth() + 1).padStart(2, '0')
    const year = dateObj.getFullYear().toString()

    return pattern
      .replace(/dd/g, day)
      .replace(/MM/g, month)
      .replace(/yyyy/g, year)
  }

  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(dateObj)
}

/**
 * Format relative time (e.g., "2 hours ago", "3 days ago")
 */
export function formatRelativeTime(timestamp: string | number | Date): string {
  const date = timestamp instanceof Date 
    ? timestamp
    : new Date(timestamp)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffSecs = Math.floor(diffMs / 1000)
  const diffMins = Math.floor(diffSecs / 60)
  const diffHours = Math.floor(diffMins / 60)
  const diffDays = Math.floor(diffHours / 24)

  if (diffDays > 0) {
    return `há ${diffDays} ${diffDays === 1 ? 'dia' : 'dias'}`
  }
  if (diffHours > 0) {
    return `há ${diffHours} ${diffHours === 1 ? 'hora' : 'horas'}`
  }
  if (diffMins > 0) {
    return `há ${diffMins} ${diffMins === 1 ? 'minuto' : 'minutos'}`
  }
  return 'agora mesmo'
}

/**
 * Format date with specific locale
 */
export function formatDateWithLocale(
  date: string | Date,
  locale: string = 'pt-BR',
  options?: Intl.DateTimeFormatOptions
): string {
  const dateObj = date instanceof Date ? date : new Date(date)
  const defaultOptions: Intl.DateTimeFormatOptions = {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }

  return new Intl.DateTimeFormat(locale, {
    ...defaultOptions,
    ...options,
  }).format(dateObj)
}

/**
 * Get color for change (green for positive, red for negative)
 */
export function getChangeColor(value: number): string {
  if (value > 0) {
    return '#22c55e' // green-500
  }
  if (value < 0) {
    return '#ef4444' // red-500
  }
  return '#9ca3af' // gray-400
}

/**
 * Get icon name for change direction
 */
export function getChangeIcon(value: number): string {
  if (value > 0) {
    return 'ArrowUpRight'
  }
  if (value < 0) {
    return 'ArrowDownRight'
  }
  return 'Activity'
}

/**
 * Debounce function
 */
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: ReturnType<typeof setTimeout>
  return (...args: Parameters<T>) => {
    clearTimeout(timeout)
    timeout = setTimeout(() => func(...args), wait)
  }
}

/**
 * Throttle function
 */
export function throttle<T extends (...args: any[]) => any>(
  func: T,
  limit: number
): (...args: Parameters<T>) => void {
  let inThrottle: ReturnType<typeof setTimeout>
  return (...args: Parameters<T>) => {
    if (!inThrottle) {
      func(...args)
      inThrottle = setTimeout(() => {
        inThrottle = undefined as any
      }, limit)
    }
  }
}

/**
 * Generate unique ID
 */
export function generateId(prefix: string = 'id'): string {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
}

/**
 * Sleep function for async delays
 */
export function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

/**
 * Clamp a value between min and max
 */
export function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max)
}

/**
 * Round a number to specified decimal places
 */
export function roundTo(value: number, decimals: number = 2): number {
  const factor = Math.pow(10, decimals)
  return Math.round(value * factor) / factor
}