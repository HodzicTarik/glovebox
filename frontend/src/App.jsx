import { useEffect, useState } from 'react'
import { getHealth } from './services/api.js'

const STATES = {
  loading: {
    title: 'Checking…',
    text: 'Waiting for an answer from the API.',
    dot: 'bg-slate-400 motion-safe:animate-pulse',
  },
  ok: {
    title: 'Everything works',
    text: 'The API and the database answer.',
    dot: 'bg-green-600',
  },
  databaseDown: {
    title: "The database doesn't answer",
    text: "The API works, but it can't reach the database.",
    dot: 'bg-amber-500',
    canRetry: true,
  },
  apiUnreachable: {
    title: "The API can't be reached",
    text: 'Check that the backend is running.',
    dot: 'bg-red-600',
    canRetry: true,
  },
}

async function checkHealth() {
  try {
    const health = await getHealth()
    return health.database === 'ok' ? 'ok' : 'databaseDown'
  } catch {
    return 'apiUnreachable'
  }
}

export default function App() {
  const [state, setState] = useState('loading')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let ignore = false
    checkHealth().then((result) => {
      if (!ignore) setState(result)
    })
    return () => {
      ignore = true
    }
  }, [attempt])

  function retry() {
    setState('loading')
    setAttempt(attempt + 1)
  }

  const { title, text, dot, canRetry } = STATES[state]

  return (
    <main className="flex min-h-dvh flex-col items-center justify-center bg-slate-50 px-4 py-8 text-slate-900">
      <div className="w-full max-w-sm">
        <h1 className="text-3xl font-semibold tracking-tight">Glovebox</h1>
        <p className="mt-1 text-slate-600">Your car service book</p>

        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
          <div role="status">
            <h2 className="flex items-center gap-3 text-lg font-medium">
              <span
                aria-hidden="true"
                className={`size-3 shrink-0 rounded-full ${dot}`}
              />
              {title}
            </h2>
            <p className="mt-1 text-slate-600">{text}</p>
          </div>

          {canRetry && (
            <button
              type="button"
              onClick={retry}
              className="mt-5 min-h-11 w-full cursor-pointer rounded-lg bg-slate-900 px-4 font-medium text-white hover:bg-slate-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
            >
              Try again
            </button>
          )}
        </section>
      </div>
    </main>
  )
}
