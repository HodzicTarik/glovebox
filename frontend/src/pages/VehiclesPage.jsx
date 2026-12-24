import Button from '../components/Button.jsx'
import LicensePlate from '../components/LicensePlate.jsx'
import PageState from '../components/PageState.jsx'
import { formatTodaysMileage } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import { getVehicles } from '../services/api.js'
import { useSession } from '../stores/session.js'

function VehicleCard({ vehicle }) {
  return (
    <li className="rounded-xl border border-stone-200 bg-white p-5">
      <h2 className="text-lg font-medium wrap-anywhere">
        {vehicle.make} {vehicle.model}
      </h2>
      <div className="mt-2 flex items-center gap-3">
        <LicensePlate>{vehicle.license_plate}</LicensePlate>
        <span className="text-stone-600">{vehicle.year}</span>
      </div>
      <p className="mt-3">{formatTodaysMileage(vehicle.mileage)}</p>
    </li>
  )
}

export default function VehiclesPage() {
  const user = useSession((session) => session.user)
  const { status, data: vehicles, error, reload } = useLoad(getVehicles)

  if (status !== 'loaded') {
    return <PageState status={status} error={error} onRetry={reload} />
  }

  const isEmpty = vehicles.length === 0
  const addButton = <Button to="/vehicles/new">Add a vehicle</Button>

  return (
    <>
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">My vehicles</h1>
        {!isEmpty && addButton}
      </div>

      {isEmpty ? (
        <>
          <p className="mt-4 mb-5">No vehicles yet. Add your first one.</p>
          {addButton}
        </>
      ) : (
        <ul className="mt-4 space-y-4">
          {vehicles.map((vehicle) => (
            <VehicleCard key={vehicle.id} vehicle={vehicle} />
          ))}
        </ul>
      )}

      <p className="mt-8 wrap-anywhere text-stone-600">Logged in as {user.email}</p>
    </>
  )
}
