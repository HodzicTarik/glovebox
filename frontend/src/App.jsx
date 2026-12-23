import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import { useSession } from './stores/session.js'

function Loading() {
  return (
    <p role="status" className="text-slate-600">
      Loading…
    </p>
  )
}

function ServerError() {
  const loadUser = useSession((session) => session.loadUser)

  return (
    <div role="alert">
      <h2 className="text-lg font-medium">We can't reach the server</h2>
      <p className="mt-1 text-slate-600">Please try again.</p>
      <button
        type="button"
        onClick={loadUser}
        className="mt-5 min-h-11 w-full cursor-pointer rounded-lg bg-slate-900 px-4 font-medium text-white hover:bg-slate-700"
      >
        Try again
      </button>
    </div>
  )
}

// Logged-out users only have these two pages. Every other address leads to the
// login, so a new page can't be left unprotected by mistake.
function LoggedOutRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}

function LoggedInRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

const CONTENT = {
  loading: Loading,
  error: ServerError,
  loggedOut: LoggedOutRoutes,
  loggedIn: LoggedInRoutes,
}

export default function App() {
  const Content = CONTENT[useSession((session) => session.status)]

  return (
    <BrowserRouter>
      <main className="flex min-h-dvh flex-col items-center justify-center bg-slate-50 px-4 py-8 text-slate-900">
        <div className="w-full max-w-sm">
          <h1 className="text-3xl font-semibold tracking-tight">Glovebox</h1>
          <p className="mt-1 text-slate-600">Your car service book</p>
          <section className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
            <Content />
          </section>
        </div>
      </main>
    </BrowserRouter>
  )
}
