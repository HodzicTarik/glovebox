import { Link } from 'react-router'
import Button from '../components/Button.jsx'
import Layout from '../components/Layout.jsx'
import LicensePlate from '../components/LicensePlate.jsx'
import PageState from '../components/PageState.jsx'
import { formatTodaysMileage } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import { getVehicles } from '../services/api.js'
import { useSession } from '../stores/session.js'

function VehicleCard({ vehicle }) {
  return (
    <li className="relative rounded-lg bg-white p-4 lg:px-5 lg:py-4.5">
      <h2 className="text-lg font-semibold wrap-anywhere">
        {/* The link covers the whole card. */}
        <Link
          to={`/vehicles/${vehicle.id}`}
          className="after:absolute after:inset-0 hover:underline focus-visible:underline"
        >
          {vehicle.make} {vehicle.model}
        </Link>
      </h2>
      <div className="mt-2 flex items-center gap-3">
        <LicensePlate>{vehicle.license_plate}</LicensePlate>
        <span className="text-stone-600">{vehicle.year}</span>
      </div>
      <p className="mt-2">{formatTodaysMileage(vehicle.mileage)}</p>
    </li>
  )
}

export default function VehiclesPage() {
  const user = useSession((session) => session.user)
  const { status, data: vehicles, error, reload } = useLoad(getVehicles)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }

  const isEmpty = vehicles.length === 0
  const addButton = <Button to="/vehicles/new">Add a vehicle</Button>

  const band = (
    <div className="flex items-center justify-between gap-4">
      <h1 className="text-title font-semibold">My vehicles</h1>
      {!isEmpty && addButton}
    </div>
  )

  return (
    <Layout title={band}>
      {isEmpty ? (
        <>
          <p className="mb-5">No vehicles yet. Add your first one.</p>
          {addButton}
        </>
      ) : (
        <ul className="space-y-5">
          {vehicles.map((vehicle) => (
            <VehicleCard key={vehicle.id} vehicle={vehicle} />
          ))}
        </ul>
      )}

      <p className="mt-6 text-sm wrap-anywhere text-stone-600">
        Logged in as {user.email}
      </p>
    </Layout>
  )
}
