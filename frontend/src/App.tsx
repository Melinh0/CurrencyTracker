import { Routes, Route, Navigate, useRouteError } from 'react-router-dom'
import { Layout } from '@/components/layout/Layout'
import { Overview } from '@/pages/Overview'
import { Comparison } from '@/pages/Comparison'
import { Predictions } from '@/pages/Predictions'
import { Correlation } from '@/pages/Correlation'
import { Alerts } from '@/pages/Alerts'
import { Button } from '@/components/ui/Button'
import { RefreshCw } from 'lucide-react'

function ErrorFallback() {
  const error = useRouteError()
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 dark:bg-gray-900">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Erro na página</h1>
        <p className="text-gray-500 dark:text-gray-400 mb-4">
          Ocorreu um erro ao carregar esta página.
        </p1>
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
    <Layout>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/comparison" element={<Comparison />} />
        <Route path="/predictions" element={<Predictions />} />
        <Route path="/correlation" element={<Correlation />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/settings" element={
          <div className="py-12 text-center">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">Em breve</h2>
            <p className="text-gray-500 dark:text-gray-400">Esta funcionalidade está em desenvolvimento.</p>
          </div>
        } />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  )
}

export default App
