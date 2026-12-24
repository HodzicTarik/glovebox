import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router'
import Layout from './components/Layout.jsx'
import PageState from './components/PageState.jsx'
import LoginPage from './pages/LoginPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import VehicleFormPage from './pages/VehicleFormPage.jsx'
import VehiclesPage from './pages/VehiclesPage.jsx'
import { useSession } from './stores/session.js'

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
      <Route path="/" element={<VehiclesPage />} />
      <Route path="/vehicles/new" element={<VehicleFormPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

// Every page starts at the top, also after going back.
function StartAtTop() {
  const { pathname } = useLocation()

  useEffect(() => {
    // Otherwise the browser would scroll to the old position after going back.
    window.history.scrollRestoration = 'manual'
    window.scrollTo(0, 0)
  }, [pathname])

  return null
}

// What a user sees before they are logged in.
function StartPage({ status }) {
  const loadUser = useSession((session) => session.loadUser)

  return (
    <main className="flex min-h-dvh flex-col items-center justify-center px-4 py-8">
      <div className="w-full max-w-sm">
        <h1 className="text-3xl font-semibold tracking-tight">Glovebox</h1>
        <p className="mt-1 text-stone-600">Your car service book</p>
        <section className="mt-6 rounded-xl border border-stone-200 bg-white p-5">
          {status === 'loggedOut' ? (
            <LoggedOutRoutes />
          ) : (
            <PageState status={status} onRetry={loadUser} />
          )}
        </section>
      </div>
    </main>
  )
}

export default function App() {
  const status = useSession((session) => session.status)

  return (
    <BrowserRouter>
      <StartAtTop />
      {status === 'loggedIn' ? (
        <Layout>
          <LoggedInRoutes />
        </Layout>
      ) : (
        <StartPage status={status} />
      )}
    </BrowserRouter>
  )
}
