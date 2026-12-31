import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router'
import { Band } from './components/Layout.jsx'
import PageState from './components/PageState.jsx'
import WakingUp from './components/WakingUp.jsx'
import ItemFormPage from './pages/ItemFormPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import ManualFormPage from './pages/ManualFormPage.jsx'
import MileageFormPage from './pages/MileageFormPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import ServiceFormPage from './pages/ServiceFormPage.jsx'
import VehicleFormPage from './pages/VehicleFormPage.jsx'
import VehiclePage from './pages/VehiclePage.jsx'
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
      <Route path="/vehicles/:vehicleId" element={<VehiclePage />} />
      <Route path="/vehicles/:vehicleId/edit" element={<VehicleFormPage />} />
      <Route
        path="/vehicles/:vehicleId/mileage/new"
        element={<MileageFormPage />}
      />
      <Route path="/vehicles/:vehicleId/items/new" element={<ItemFormPage />} />
      <Route
        path="/vehicles/:vehicleId/items/:itemId/edit"
        element={<ItemFormPage />}
      />
      <Route
        path="/vehicles/:vehicleId/services/new"
        element={<ServiceFormPage />}
      />
      <Route
        path="/vehicles/:vehicleId/services/:serviceId/edit"
        element={<ServiceFormPage />}
      />
      <Route path="/vehicles/:vehicleId/manual" element={<ManualFormPage />} />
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
    <div className="flex min-h-dvh flex-col">
      <Band>
        <h1 className="text-logo font-bold text-espresso">Glovebox</h1>
        <p className="mt-1 text-sm text-stone-600">Your car service book</p>
      </Band>
      {/* The margins of the section center it. If the window is too low, they
          are 0, so the page scrolls and nothing is cut off. */}
      <main className="flex flex-1 px-4 py-6">
        <section className="m-auto w-full max-w-sm rounded-xl border border-line bg-white p-4 lg:p-6">
          {status === 'loggedOut' ? (
            <LoggedOutRoutes />
          ) : (
            <>
              <PageState status={status} onRetry={loadUser} />
              {status === 'loading' && <WakingUp />}
            </>
          )}
        </section>
      </main>
    </div>
  )
}

export default function App() {
  const status = useSession((session) => session.status)

  return (
    <BrowserRouter>
      <StartAtTop />
      {status === 'loggedIn' ? (
        <LoggedInRoutes />
      ) : (
        <StartPage status={status} />
      )}
    </BrowserRouter>
  )
}
