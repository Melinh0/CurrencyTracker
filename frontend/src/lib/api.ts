import axios, { type AxiosInstance } from 'axios'

/**
 * API base URL from environment or default
 */
const API_BASE_URL = import.meta.env?.VITE_API_URL || 'http://localhost:8000/api/v1'

/**
 * Create axios instance for API calls
 */
const axiosInstance: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for adding auth token
axiosInstance.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor for error handling
axiosInstance.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('authToken')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// ==================== Types ====================

/**
 * Exchange rate response
 */
export type ExchangeRateLatest = {
  base: string
  quote: string
  rate: number
  timestamp: string
  bid?: number
  ask?: number
  spread?: number
  source?: string
}

/**
 * Rate statistics
 */
export type RateStatistics = {
  base?: string
  quote?: string
  count: number
  avg_rate?: number
  min_rate?: number
  max_rate?: number
  stddev_rate?: number
  volatility?: number
}

/**
 * Alert response type
 */
export type AlertResponse = {
  id: number
  name: string
  description?: string
  base_currency: string
  quote_currency: string
  condition_type: 'above' | 'below' | 'change_pct' | 'volatility'
  threshold_value: number
  check_interval_seconds: number
  cooldown_seconds: number
  is_active: boolean
  last_triggered?: string
  created_at: string
  priority: 'low' | 'medium' | 'high' | 'critical'
  notify_telegram: boolean
  notify_discord: boolean
  notify_email: boolean
  notify_webhook: boolean
  webhook_url?: string
}

/**
 * Alert creation request type
 */
export type AlertCreateRequest = {
  name: string
  description?: string
  base_currency: string
  quote_currency: string
  condition_type: 'above' | 'below' | 'change_pct' | 'volatility'
  threshold_value: number
  check_interval_seconds: number
  cooldown_seconds: number
  priority: 'low' | 'medium' | 'high' | 'critical'
  notify_telegram: boolean
  notify_discord: boolean
  notify_email: boolean
  notify_webhook: boolean
  webhook_url?: string
}

/**
 * Prediction response type
 */
export type PredictionResponse = {
  predictions: Array<{
    date: string
    predicted_rate: number
    upper_bound: number
    lower_bound: number
    confidence?: number
  }>
  confidence_level?: number
  model?: {
    model_type?: string
    name?: string
  }
  base?: string
  horizon_days: number
}

/**
 * Prediction request type
 */
export type PredictionRequest = {
  base_currency: string
  quote_currency: string
  horizon_days: number
  model_type?: string
}

/**
 * Model response type
 */
export type ModelResponse = {
  uuid?: string
  model_type: string
  name: string
  version: string
  trained_at: string
  is_active?: boolean
  is_production?: boolean
  accuracy?: number
  mae?: number
  rmse?: number
  train_mae?: number
  train_rmse?: number
  val_mae?: number
  val_rmse?: number
}

/**
 * Health check response
 */
export type HealthResponse = {
  status: 'healthy' | 'unhealthy'
  version: string
  services?: Record<string, { status: string }>
}

/**
 * Currency info (from YAML config: name, symbol, countries)
 */
export type CurrencyInfo = {
  code: string
  name: string
  symbol?: string
  symbol_native?: string
  priority?: string
  category?: string
  decimal_places?: number
  countries?: string[]
  sources?: string[]
}

export type CurrencyConfigResponse = {
  base_currency: string
  currencies: CurrencyInfo[]
}

// ==================== API Methods ====================

/**
 * Get latest exchange rates
 */
async function getLatestRates(baseCurrency: string) {
  const response = await axiosInstance.get<ExchangeRateLatest[]>(`rates/${baseCurrency}/latest`)
  return response.data
}

/**
 * Get exchange rate history
 */
async function getRatesHistory(params: {
  base: string
  quote: string
  start_date: string
  end_date: string
  limit?: number
}) {
  const response = await axiosInstance.get<ExchangeRateLatest[]>(
    `rates/${params.base}/${params.quote}/history`,
    { params: { start_date: params.start_date, end_date: params.end_date, limit: params.limit } }
  )
  return response.data
}

/**
 * Get exchange rate history (legacy signature)
 */
async function getRateHistory(
  baseCurrency: string,
  quoteCurrency: string,
  days: number = 30
) {
  const response = await axiosInstance.get<ExchangeRateLatest[]>(
    `rates/${baseCurrency}/${quoteCurrency}/history`,
    { params: { days } }
  )
  return response.data
}

/**
 * Get rate statistics
 */
async function getRateStatistics(
  baseCurrency: string,
  quoteCurrency: string,
  days: number = 30
) {
  const response = await axiosInstance.get<RateStatistics>(
    `rates/${baseCurrency}/${quoteCurrency}/statistics`,
    { params: { days } }
  )
  return response.data
}

/**
 * Collect new rate data
 */
async function collect(baseCurrency: string) {
  const response = await axiosInstance.post('rates/collect', { base: baseCurrency })
  return response.data
}

/**
 * Get all alerts
 */
async function getAlerts() {
  const response = await axiosInstance.get<AlertResponse[]>('alerts')
  return response.data
}

/**
 * Get single alert by ID
 */
async function getAlert(id: number) {
  const response = await axiosInstance.get<AlertResponse>(`alerts/${id}`)
  return response.data
}

/**
 * Create new alert
 */
async function createAlert(data: AlertCreateRequest) {
  const response = await axiosInstance.post<AlertResponse>('alerts', data)
  return response.data
}

/**
 * Update existing alert
 */
async function updateAlert(id: number, data: Partial<AlertCreateRequest>) {
  const response = await axiosInstance.patch<AlertResponse>(`alerts/${id}`, data)
  return response.data
}

/**
 * Delete alert
 */
async function deleteAlert(id: number) {
  const response = await axiosInstance.delete(`alerts/${id}`)
  return response.data
}

/**
 * Toggle alert status
 */
async function toggleAlert(id: number) {
  const response = await axiosInstance.patch<AlertResponse>(`alerts/${id}/toggle`)
  return response.data
}

/**
 * Get predictions
 */
async function getPrediction(
  baseCurrency: string,
  quoteCurrency: string,
  horizonDays: number = 30,
  modelType: string = 'auto'
) {
  const response = await axiosInstance.get<PredictionResponse>(
    `predictions/${baseCurrency}/${quoteCurrency}`,
    { params: { horizon_days: horizonDays, model_type: modelType } }
  )
  return response.data
}

/**
 * Generate prediction
 */
async function generatePrediction(request: PredictionRequest) {
  const response = await axiosInstance.post<PredictionResponse>('predictions', request)
  return response.data
}

/**
 * Get available models
 */
async function getModels() {
  const response = await axiosInstance.get<ModelResponse[]>('models')
  return response.data
}

/**
 * Train model
 */
async function trainModels(params: {
  base_currency: string
  quote_currency: string
  model_types?: string[]
  model_type?: string
  horizon_days: number
}) {
  const response = await axiosInstance.post<{ model: ModelResponse }>('models/train', params)
  return response.data
}

/**
 * Get correlation data
 */
async function getCorrelation(
  baseCurrencies: string[],
  days: number = 90
) {
  const response = await axiosInstance.get<{
    data: Array<{ x: string; y: string; value: number }>
    currencies: string[]
  }>(`correlation`, {
    params: {
      currencies: baseCurrencies.join(','),
      days,
    },
  })
  return response.data
}

/**
 * Health check
 */
async function healthCheck() {
  const response = await axiosInstance.get<HealthResponse>('health')
  return response.data
}

/**
 * Get currency metadata (name, symbol, countries) from YAML config
 */
async function getCurrencyConfig() {
  const response = await axiosInstance.get<CurrencyConfigResponse>('currencies/config/list')
  return response.data
}

/**
 * Get currencies registered in the database
 */
async function getCurrencies() {
  const response = await axiosInstance.get<CurrencyInfo[]>('currencies/')
  return response.data
}

// ==================== API Client with methods attached ====================

type ApiClient = {
  getLatestRates: typeof getLatestRates
  getRateHistory: typeof getRateHistory
  getRatesHistory: typeof getRatesHistory
  getRateStatistics: typeof getRateStatistics
  collect: typeof collect
  getAlerts: typeof getAlerts
  getAlert: typeof getAlert
  createAlert: typeof createAlert
  updateAlert: typeof updateAlert
  deleteAlert: typeof deleteAlert
  toggleAlert: typeof toggleAlert
  getPrediction: typeof getPrediction
  getPredictions: typeof getPrediction
  generatePrediction: typeof generatePrediction
  getModels: typeof getModels
  trainModels: typeof trainModels
  getCorrelation: typeof getCorrelation
  healthCheck: typeof healthCheck
  getCurrencyConfig: typeof getCurrencyConfig
  getCurrencies: typeof getCurrencies
}

/**
 * API client with all methods attached to axios instance
 */
export const api: AxiosInstance & ApiClient = Object.assign(axiosInstance, {
  getLatestRates,
  getRateHistory,
  getRatesHistory,
  getRateStatistics,
  collect,
  getAlerts,
  getAlert,
  createAlert,
  updateAlert,
  deleteAlert,
  toggleAlert,
  getPrediction,
  getPredictions: getPrediction,
  generatePrediction,
  getModels,
  trainModels,
  getCorrelation,
  healthCheck,
  getCurrencyConfig,
  getCurrencies,
})

/**
 * API client with all methods separately exported
 */
export const apiClient: ApiClient = {
  getLatestRates,
  getRateHistory,
  getRatesHistory,
  getRateStatistics,
  collect,
  getAlerts,
  getAlert,
  createAlert,
  updateAlert,
  deleteAlert,
  toggleAlert,
  getPrediction,
  getPredictions: getPrediction,
  generatePrediction,
  getModels,
  trainModels,
  getCorrelation,
  healthCheck,
  getCurrencyConfig,
  getCurrencies,
}