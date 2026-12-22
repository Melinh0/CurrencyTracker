import axios, { type AxiosInstance } from 'axios'

const API_BASE_URL = import.meta.env?.VITE_API_URL || 'http://localhost:8000/api/v1'

const axiosInstance: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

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
  history_days?: number
  history_points?: number
  requested_model?: string
  used_fallback?: boolean
}

export type OpportunityItem = {
  id: string
  name: string
  issuer: string
  kind: string
  risk: string
  liquidity: string
  unit_note: string
  currency: string
  unit_price: number | null
  minimum: number | null
  yield_pct: number
  ticker: string | null
  source: string
  quotes_collected: number
  uses_collected_data: boolean
  projected_value: number
  projected_profit: number
  projected_pct: number
  score: number
  best?: boolean
}

export type OpportunitiesResponse = {
  currency: string
  horizon_days: number
  amount: number
  items: OpportunityItem[]
  best_id: string | null
  disclaimer: string
}

export type PredictionRequest = {
  base_currency: string
  quote_currency: string
  horizon_days: number
  model_type?: string
}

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
  test_mae?: number
  test_rmse?: number
}

export type SimulationResponse = {
  base: string
  quote: string
  amount: number
  amount_in_quote: boolean
  invested_base: number
  units: number
  current_rate: number
  horizon_days: number
  confidence_level: number
  model?: { model_type?: string; name?: string }
  generated_at: string
  predictions: Array<{
    day: number
    date: string
    predicted_rate: number
    lower_bound: number
    upper_bound: number
    future_value: number
    future_value_lower: number
    future_value_upper: number
    pnl: number
    pnl_pct: number
  }>
  final: {
    day: number
    date: string
    predicted_rate: number
    predicted_rate_lower: number
    predicted_rate_upper: number
    future_value: number
    future_value_lower: number
    future_value_upper: number
    pnl: number
    pnl_pct: number
    verdict: 'valoriza' | 'desvaloriza' | 'estavel'
  }
}

export type ChatResponse = {
  reply: string
  intent: string
  simulation?: SimulationResponse
  prediction?: PredictionResponse
  context?: Record<string, unknown>
  horizon_options?: number[]
  llm_model?: string | null
  suggestions: string[]
  sources?: string[]
}

export type RiskLevel = 'zero' | 'baixo' | 'moderado'

export type PassiveInstrument = {
  id: string
  name: string
  issuer: string
  kind: string
  risk: RiskLevel
  yield_basis: string
  reference_yield_pct: number
  liquidity: string
  daily_accrual: boolean
  minimum: string
  access: string
  where: string
  notes: string
}

export type CurrencyInvestmentProfile = {
  currency: string
  currency_name: string
  risk_free_rate_name: string
  risk_free_reference_pct: number
  deposit_guarantee: string
  summary: string
  wallet_note: string
  instruments: PassiveInstrument[]
  rate_to_brl?: number | null
  rate_timestamp?: string | null
}

export type InvestmentSummary = {
  currency: string
  currency_name: string
  risk_free_rate_name: string
  risk_free_reference_pct: number
  instrument_count: number
}

export type SimulationResult = {
  final_value: number
  gain: number
  effective_pct: number
  annual_pct: number
  daily_accrual: number
  days: number
  instrument_id: string
  instrument_name: string
  final_value_brl?: number | null
  gain_brl?: number | null
  currency: string
}

async function getInvestmentSummaries() {
  const response = await axiosInstance.get<{ currencies: InvestmentSummary[] }>('investments')
  return response.data.currencies
}

async function getInvestmentProfile(currency: string) {
  const response = await axiosInstance.get<CurrencyInvestmentProfile>(`investments/${currency}`)
  return response.data
}

async function simulateInvestment(params: {
  currency: string
  instrument_id: string
  amount: number
  days: number
}) {
  const response = await axiosInstance.get<SimulationResult>(
    `investments/${params.currency}/simulate`,
    { params: { instrument_id: params.instrument_id, amount: params.amount, days: params.days } }
  )
  return response.data
}

export type CompareItem = {
  instrument_id: string
  instrument_name: string
  risk: RiskLevel
  kind: string
  reference_yield_pct: number
  final_value: number
  gain: number
  effective_pct: number
  annual_pct: number
  daily_accrual: number
  final_value_brl?: number | null
  gain_brl?: number | null
}

export type CompareResult = {
  currency: string
  amount: number
  days: number
  rate_to_brl?: number | null
  items: CompareItem[]
}

async function compareInvestment(params: { currency: string; amount: number; days: number }) {
  const response = await axiosInstance.get<CompareResult>(
    `investments/${params.currency}/compare`,
    { params: { amount: params.amount, days: params.days } }
  )
  return response.data
}

export type HealthResponse = {
  status: 'healthy' | 'unhealthy'
  version: string
  services?: Record<string, { status: string }>
}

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

async function getLatestRates(baseCurrency: string) {
  const response = await axiosInstance.get<ExchangeRateLatest[]>(`rates/${baseCurrency}/latest`)
  return response.data
}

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

async function collect(baseCurrency: string) {
  const response = await axiosInstance.post('rates/collect', { base: baseCurrency })
  return response.data
}

async function getAlerts() {
  const response = await axiosInstance.get<AlertResponse[]>('alerts')
  return response.data
}

async function getAlert(id: number) {
  const response = await axiosInstance.get<AlertResponse>(`alerts/${id}`)
  return response.data
}

async function createAlert(data: AlertCreateRequest) {
  const response = await axiosInstance.post<AlertResponse>('alerts', data)
  return response.data
}

async function updateAlert(id: number, data: Partial<AlertCreateRequest>) {
  const response = await axiosInstance.patch<AlertResponse>(`alerts/${id}`, data)
  return response.data
}

async function deleteAlert(id: number) {
  const response = await axiosInstance.delete(`alerts/${id}`)
  return response.data
}

async function toggleAlert(id: number) {
  const response = await axiosInstance.patch<AlertResponse>(`alerts/${id}/toggle`)
  return response.data
}

async function getPrediction(
  baseCurrency: string,
  quoteCurrency: string,
  horizonDays: number = 30,
  modelType: string = 'auto',
  confidenceLevel?: number
) {
  const response = await axiosInstance.get<PredictionResponse>(
    `predictions/${baseCurrency}/${quoteCurrency}`,
    {
      params: {
        horizon_days: horizonDays,
        model_type: modelType,
        ...(confidenceLevel ? { confidence_level: confidenceLevel } : {}),
      },
    }
  )
  return response.data
}

async function generatePrediction(request: PredictionRequest) {
  const response = await axiosInstance.post<PredictionResponse>('predictions', request)
  return response.data
}

async function getModels(quote?: string) {
  const response = await axiosInstance.get<ModelResponse[]>('models', {
    params: quote ? { quote } : {},
  })
  return response.data
}

async function getOpportunities(currency: string, horizonDays: number, amount: number) {
  const response = await axiosInstance.get<OpportunitiesResponse>('opportunities', {
    params: { currency, horizon_days: horizonDays, amount },
  })
  return response.data
}

async function trainModels(params: {
  target_currency: string
  base_currency: string
  model_types?: string[]
  model_type?: string
  prediction_horizon: number
  lookback_days?: number
  test_size?: number
  min_training_samples?: number
}) {
  const response = await axiosInstance.post<{ model: ModelResponse }>('models/train', params)
  return response.data
}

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

async function assistantChat(message: string, context?: Record<string, unknown>, sessionId?: string) {
  const response = await axiosInstance.post<ChatResponse>('assistant/chat', {
    message,
    context,
    session_id: sessionId,
  })
  return response.data
}

async function simulateTrade(params: {
  base_currency: string
  quote_currency: string
  amount: number
  amount_in_quote?: boolean
  horizon_days: number
  confidence_level?: number
}) {
  const response = await axiosInstance.post<SimulationResponse>('assistant/simulate', params)
  return response.data
}

async function healthCheck() {
  const response = await axiosInstance.get<HealthResponse>('health')
  return response.data
}

async function getCurrencyConfig() {
  const response = await axiosInstance.get<CurrencyConfigResponse>('currencies/config/list')
  return response.data
}

async function getCurrencies() {
  const response = await axiosInstance.get<CurrencyInfo[]>('currencies/')
  return response.data
}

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
  assistantChat: typeof assistantChat
  simulateTrade: typeof simulateTrade
  healthCheck: typeof healthCheck
  getCurrencyConfig: typeof getCurrencyConfig
  getCurrencies: typeof getCurrencies
  getInvestmentSummaries: typeof getInvestmentSummaries
  getInvestmentProfile: typeof getInvestmentProfile
  simulateInvestment: typeof simulateInvestment
  compareInvestment: typeof compareInvestment
  getOpportunities: typeof getOpportunities
}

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
  assistantChat,
  simulateTrade,
  healthCheck,
  getCurrencyConfig,
  getCurrencies,
  getInvestmentSummaries,
  getInvestmentProfile,
  simulateInvestment,
  compareInvestment,
  getOpportunities,
})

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
  assistantChat,
  simulateTrade,
  healthCheck,
  getCurrencyConfig,
  getCurrencies,
  getInvestmentSummaries,
  getInvestmentProfile,
  simulateInvestment,
  compareInvestment,
  getOpportunities,
}
