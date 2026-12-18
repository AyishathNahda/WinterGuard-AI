import { useEffect, useState } from 'react'
import { getHealth, type HealthResponse } from './api'

type Connection =
  | { state: 'loading' }
  | { state: 'connected'; health: HealthResponse }
  | { state: 'disconnected'; message: string }

export default function App() {
  const [attempt, setAttempt] = useState(0)
  const [connection, setConnection] = useState<Connection>({ state: 'loading' })

  useEffect(() => {
    const controller = new AbortController()
    getHealth(controller.signal).then(
      health => {
        if (!controller.signal.aborted) setConnection({ state: 'connected', health })
      },
      error => {
        if (!controller.signal.aborted) setConnection({
          state: 'disconnected',
          message: error instanceof Error ? error.message : 'Connection check failed.',
        })
      },
    )
    return () => controller.abort()
  }, [attempt])

  const pending = connection.state === 'loading'
  return (
    <main className="grid min-h-dvh place-items-center bg-slate-50 px-6 text-slate-900">
      <div className="w-full max-w-md border-l-4 border-teal-700 pl-5">
        <p className="text-sm font-semibold tracking-widest text-teal-800 uppercase">
          Development · 1C
        </p>
        <h1 className="my-3 text-4xl font-bold tracking-tight sm:text-5xl">WinterGuard AI</h1>
        <h2 className="mt-6 font-semibold">Backend connection</h2>
        <div role="status" className="mt-1 min-h-14 text-slate-700">
          {pending && (attempt ? 'Checking again…' : 'Checking connection…')}
          {connection.state === 'connected' && (
            <p><strong className="text-teal-800">Connected</strong> · {connection.health.name} v{connection.health.version}</p>
          )}
          {connection.state === 'disconnected' && (
            <p><strong className="text-red-800">Disconnected</strong> · {connection.message}</p>
          )}
        </div>
        <button type="button" disabled={pending} onClick={() => {
          setConnection({ state: 'loading' })
          setAttempt(n => n + 1)
        }} className="mt-4 rounded-lg bg-teal-800 px-5 py-3 font-semibold text-white hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-teal-800 disabled:opacity-60">
          {pending ? 'Checking…' : connection.state === 'connected' ? 'Check again' : 'Retry'}
        </button>
      </div>
    </main>
  )
}
