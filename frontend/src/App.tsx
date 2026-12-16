import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from '@/components/layout/Layout'
import { Overview } from '@/pages/Overview'
import { Comparison } from '@/pages/Comparison'
import { Predictions } from '@/pages/Predictions'
import { Assistant } from '@/pages/Assistant'
import { Correlation } from '@/pages/Correlation'
import { Alerts } from '@/pages/Alerts'
import { Investments } from '@/pages/Investments'
import { Opportunities } from '@/pages/Opportunities'
import { Settings } from '@/pages/Settings'
import { Button } from '@/components/ui/Button'
import { RefreshCw } from 'lucide-react'
import { Component, ReactNode } from 'react'

interface ErrorBoundaryProps {
  children: ReactNode
  fallback?: ReactNode
}

interface ErrorBoundaryState {
  hasError: boolean
  error?: Error
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: unknown) {
    console.error('Error caught by boundary:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || <ErrorFallback />
    }
    return this.props.children
  }
}

function ErrorFallback() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 dark:bg-gray-900">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Erro na página</h1>
        <p className="text-gray-500 dark:text-gray-400 mb-4">
          Ocorreu um erro ao carregar esta página.
        </p>
        <Button onClick={() => (window.location.href = '/')}>
          <RefreshCw className="h-4 w-4 mr-2" />
          Voltar ao início
        </Button>
      </div>
    </div>
  )
}

function App() {
  return (
    <ErrorBoundary>
      <Layout>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/comparison" element={<Comparison />} />
          <Route path="/predictions" element={<Predictions />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/correlation" element={<Correlation />} />
          <Route path="/alerts" element={<Alerts />} />
          <Route path="/investments" element={<Investments />} />
          <Route path="/opportunities" element={<Opportunities />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </ErrorBoundary>
  )
}

export default App
