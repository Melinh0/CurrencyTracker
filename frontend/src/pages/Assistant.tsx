import { useEffect, useRef, useState } from 'react'
import { Bot, Send, Sparkles, User } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { SimulationCard } from '@/components/chat/SimulationCard'
import { api, type ChatResponse, type SimulationResponse } from '@/lib/api'
import { cn, generateId } from '@/lib/utils'

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  simulation?: SimulationResponse
  suggestions?: string[]
  llmModel?: string
  sources?: string[]
}

const DEFAULT_SUGGESTIONS = [
  'Comprei R$ 1.000 em dólar. Vai valorizar em 7 dias?',
  'Simule R$ 500 em euro para 30 dias',
  'Qual a previsão do iene para 14 dias?',
  'Comprei 200 dólares e vou vender em 60 dias',
]

const WELCOME: ChatMessage = {
  id: 'welcome',
  role: 'assistant',
  text:
    'Olá! 👋 Sou o assistente de previsões do CurrencyTracker.\n' +
    'Você pode me pedir para simular a compra de um valor em uma moeda (ex.: dólar, euro) e eu mostro ' +
    'se ela tende a valorizar ou desvalorizar nos próximos dias, com gráfico e intervalo de confiança. ' +
    'Depois é só usar os filtros de dias no card para mudar o horizonte. O que você quer simular?',
  suggestions: DEFAULT_SUGGESTIONS,
}

export function Assistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [context, setContext] = useState<Record<string, unknown> | undefined>(undefined)
  const [simLoadingFor, setSimLoadingFor] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const sessionId = useRef(generateId('sess')).current

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, loading])

  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  const send = async (text: string) => {
    const message = text.trim()
    if (!message || loading) return

    const userMsg: ChatMessage = { id: generateId('u'), role: 'user', text: message }
    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const res: ChatResponse = await api.assistantChat(message, context, sessionId)
      const assistantMsg: ChatMessage = {
        id: generateId('a'),
        role: 'assistant',
        text: res.reply,
        simulation: res.simulation,
        suggestions: res.suggestions,
        llmModel: res.llm_model ?? undefined,
        sources: res.sources,
      }
      setMessages((prev) => [...prev, assistantMsg])
      if (res.context) setContext(res.context)
    } catch (err) {
      console.error('chat error:', err)
      setMessages((prev) => [
        ...prev,
        {
          id: generateId('a'),
          role: 'assistant',
          text: 'Não consegui falar com o servidor de previsões agora 😕 Tente novamente em alguns segundos.',
          suggestions: DEFAULT_SUGGESTIONS,
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleHorizonChange = async (msg: ChatMessage, days: number) => {
    if (!msg.simulation || simLoadingFor) return
    const sim = msg.simulation
    setSimLoadingFor(msg.id)
    try {
      const res = await api.simulateTrade({
        base_currency: sim.base,
        quote_currency: sim.quote,
        amount: sim.amount,
        amount_in_quote: sim.amount_in_quote,
        horizon_days: days,
        confidence_level: sim.confidence_level,
      })
      const newMsg: ChatMessage = {
        id: generateId('a'),
        role: 'assistant',
        text:
          `Simulação refeita para ${days} ${days === 1 ? 'dia' : 'dias'}: a tendência do par ` +
          `${sim.base}/${sim.quote} é de ${res.final.verdict === 'valoriza' ? 'valorização' : res.final.verdict === 'desvaloriza' ? 'desvalorização' : 'estabilidade'} ` +
          `(${res.final.pnl_pct >= 0 ? '+' : ''}${res.final.pnl_pct.toFixed(2)}%).`,
        simulation: res,
        suggestions: [
          ...[1, 3, 7, 14, 30, 60, 90].filter((h) => h !== days).slice(0, 4).map((h) => `E em ${h} dias?`),
          'Simular outra moeda',
        ],
      }
      setMessages((prev) => [...prev, newMsg])
      setContext({ quote: res.quote, amount: res.amount, amount_in_quote: res.amount_in_quote, base: res.base })
    } catch (err) {
      console.error('simulate error:', err)
      setMessages((prev) => [
        ...prev,
        {
          id: generateId('a'),
          role: 'assistant',
          text: `Não consegui refazer a simulação para ${days} dias. 😕`,
        },
      ])
    } finally {
      setSimLoadingFor(null)
    }
  }

  const lastSuggestions =
    [...messages].reverse().find((m) => m.suggestions?.length)?.suggestions || DEFAULT_SUGGESTIONS

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-3xl flex-col space-y-4">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-gray-900 dark:text-white">
          <Sparkles className="h-6 w-6 text-primary-600" />
          Assistente de Previsão
        </h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Converse comigo para simular a compra de uma moeda e ver se ela vai valorizar ou desvalorizar no futuro.
          Respostas conversacionais usam um LLM pequeno local (Ollama) quando disponível.
        </p>
      </div>

      {}
      <div
        ref={scrollRef}
        className="flex-1 space-y-4 overflow-y-auto rounded-xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800"
        aria-live="polite"
      >
        {messages.map((msg) => (
          <div key={msg.id} className={cn('flex gap-3', msg.role === 'user' ? 'justify-end' : 'justify-start')}>
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900/40">
                <Bot className="h-5 w-5 text-primary-600 dark:text-primary-400" />
              </div>
            )}
            <div className={cn('max-w-[85%] sm:max-w-[75%]', msg.role === 'user' && 'flex flex-col items-end')}>
              <div
                className={cn(
                  'rounded-2xl px-4 py-3 text-sm whitespace-pre-line',
                  msg.role === 'user'
                    ? 'rounded-br-sm bg-primary-600 text-white'
                    : 'rounded-bl-sm bg-gray-100 text-gray-900 dark:bg-gray-900/70 dark:text-gray-100'
                )}
              >
                {msg.text}
              </div>
              {msg.llmModel && (
                <p className="mt-1 pl-1 text-[11px] text-gray-400 dark:text-gray-500">
                  🧠 LLM local: {msg.llmModel}
                </p>
              )}
              {msg.sources && msg.sources.length > 0 && (
                <p className="mt-0.5 pl-1 text-[11px] text-gray-400 dark:text-gray-500">
                  📚 Base de conhecimento: {msg.sources.join(' · ')}
                </p>
              )}
              {msg.simulation && (
                <SimulationCard
                  simulation={msg.simulation}
                  loading={simLoadingFor === msg.id}
                  onHorizonChange={(days) => handleHorizonChange(msg, days)}
                />
              )}
            </div>
            {msg.role === 'user' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gray-200 dark:bg-gray-700">
                <User className="h-5 w-5 text-gray-600 dark:text-gray-300" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900/40">
              <Bot className="h-5 w-5 text-primary-600 dark:text-primary-400" />
            </div>
            <div className="rounded-2xl rounded-bl-sm bg-gray-100 px-4 py-3 dark:bg-gray-900/70">
              <span className="flex gap-1" aria-label="Assistente digitando">
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.3s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.15s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400" />
              </span>
            </div>
          </div>
        )}
      </div>

      {}
      <div className="flex flex-wrap gap-2">
        {lastSuggestions.map((s) => (
          <button
            key={s}
            type="button"
            disabled={loading}
            onClick={() => send(s)}
            className="rounded-full border border-primary-200 bg-primary-50 px-3 py-1.5 text-xs font-medium text-primary-700 transition-colors hover:bg-primary-100 disabled:opacity-50 dark:border-primary-800 dark:bg-primary-900/30 dark:text-primary-300 dark:hover:bg-primary-900/50"
          >
            {s}
          </button>
        ))}
      </div>

      {}
      <form
        className="flex items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          send(input)
        }}
      >
        <input
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ex.: comprei R$ 2.000 em dólar e vou vender em 30 dias…"
          aria-label="Mensagem para o assistente de previsões"
          className="flex-1 rounded-xl border border-gray-300 bg-white px-4 py-3 text-sm text-gray-900 placeholder:text-gray-400 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20 dark:border-gray-600 dark:bg-gray-800 dark:text-gray-100 dark:placeholder:text-gray-500"
        />
        <Button type="submit" disabled={loading || !input.trim()} aria-label="Enviar mensagem">
          <Send className="h-4 w-4" />
          <span className="hidden sm:inline">Enviar</span>
        </Button>
      </form>
    </div>
  )
}
