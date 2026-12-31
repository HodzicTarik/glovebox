import { Link } from 'react-router'
import Button from '../components/Button.jsx'
import Layout from '../components/Layout.jsx'
import LicensePlate from '../components/LicensePlate.jsx'
import PageState from '../components/PageState.jsx'
import StatusLabel from '../components/StatusLabel.jsx'
import { formatTodaysMileage } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import { sortItems } from '../items.js'
import { getItems, getVehicles } from '../services/api.js'
import { useSession } from '../stores/session.js'

// How many items a card shows by name.
const MAX_ITEMS = 3

async function loadPage() {
  const vehicles = await getVehicles()
  return Promise.all(
    vehicles.map(async (vehicle) => ({
      vehicle,
      items: await getItems(vehicle.id),
    })),
  )
}

// The overdue and due soon items of a vehicle, as short as possible.
function UrgentItems({ items }) {
  const urgentItems = sortItems(items).filter(
    ({ status }) => status === 'overdue' || status === 'due_soon',
  )

  if (urgentItems.length === 0) {
    return (
      <p className="text-label text-stone-600">Nothing overdue or due soon</p>
    )
  }
  return (
    <>
      <ul className="space-y-1.5">
        {urgentItems.slice(0, MAX_ITEMS).map((item) => (
          <li key={item.id} className="flex items-start justify-between gap-4">
            <span className="text-label wrap-anywhere">
              {item.name}
              {item.is_estimated && (
                <span className="text-stone-600"> (estimated)</span>
              )}
            </span>
            <StatusLabel status={item.status} />
          </li>
        ))}
      </ul>
      {urgentItems.length > MAX_ITEMS && (
        <p className="mt-1 text-sm/5.25 text-stone-600">
          and {urgentItems.length - MAX_ITEMS} more
        </p>
      )}
    </>
  )
}

function VehicleCard({ vehicle, items }) {
  return (
    <li className="relative rounded-xl border border-line bg-white px-4 transition-colors hover:bg-canvas-light py-4.5 lg:grid lg:grid-cols-2 lg:gap-10 lg:px-6 lg:py-5.5">
      <div>
        <h2 className="text-xl font-bold wrap-anywhere">
          {/* The link covers the whole card. */}
          <Link
            to={`/vehicles/${vehicle.id}`}
            className="after:absolute after:inset-0 hover:underline focus-visible:underline"
          >
            {vehicle.make} {vehicle.model}
          </Link>
        </h2>
        <div className="mt-2.5 flex items-center gap-2">
          <LicensePlate>{vehicle.license_plate}</LicensePlate>
          <span className="text-label text-stone-600">{vehicle.year}</span>
        </div>
        <p className="mt-2 text-label">{formatTodaysMileage(vehicle.mileage)}</p>
      </div>
      <div className="mt-3.75 lg:mt-0.5">
        <UrgentItems items={items} />
      </div>
    </li>
  )
}

export default function VehiclesPage() {
  const user = useSession((session) => session.user)
  const { status, data: cards, reload } = useLoad(loadPage)

  if (status !== 'loaded') {
    return (
      <Layout>
        {/* Without the error, because a vehicle that was deleted while the page
            was loading must not lead to "This vehicle doesn't exist." here. */}
        <PageState status={status} onRetry={reload} />
      </Layout>
    )
  }

  const isEmpty = cards.length === 0
  const addButton = <Button to="/vehicles/new">Add a vehicle</Button>

  const band = (
    <div className="flex items-center justify-between gap-4 pt-1">
      <h1 className="text-title font-bold">My vehicles</h1>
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
        <ul className="mt-2 space-y-5 lg:mt-1">
          {cards.map(({ vehicle, items }) => (
            <VehicleCard key={vehicle.id} vehicle={vehicle} items={items} />
          ))}
        </ul>
      )}

      <p className="mt-7 text-sm wrap-anywhere text-stone-600">
        Logged in as {user.email}
      </p>
    </Layout>
  )
}
