import { useParams } from 'react-router'
import Button from '../components/Button.jsx'
import ItemList from '../components/ItemList.jsx'
import Layout from '../components/Layout.jsx'
import LicensePlate from '../components/LicensePlate.jsx'
import MileageList from '../components/MileageList.jsx'
import PageState from '../components/PageState.jsx'
import ServiceList from '../components/ServiceList.jsx'
import { FUEL_TYPES, formatLastEntry, formatTodaysMileage } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import {
  getItems,
  getMileageEntries,
  getServices,
  getVehicle,
} from '../services/api.js'

async function loadPage(vehicleId) {
  const [vehicle, items, services, entries] = await Promise.all([
    getVehicle(vehicleId),
    getItems(vehicleId),
    getServices(vehicleId),
    getMileageEntries(vehicleId),
  ])
  return { vehicle, items, services, entries }
}

function TodaysMileage({ mileage }) {
  const { last_entry, is_estimated } = mileage

  return (
    <>
      <h2 className="sr-only">Today's mileage</h2>
      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-0.5">
        <p className="text-title font-semibold">{formatTodaysMileage(mileage)}</p>
        {last_entry && (
          <p className="text-sm text-stone-600">
            {is_estimated && 'Estimated. '}
            {formatLastEntry(last_entry)}
          </p>
        )}
      </div>
    </>
  )
}

// A white area with its title above it.
// - link: stands on the right in the line of the title
function Section({ title, link, children }) {
  return (
    <section>
      <div className="mb-3 flex items-baseline justify-between gap-4">
        <h2 className="text-heading font-semibold">{title}</h2>
        {link}
      </div>
      <div className="rounded-lg bg-white px-4 py-1 lg:px-5">{children}</div>
    </section>
  )
}

export default function VehiclePage() {
  const { vehicleId } = useParams()
  const { status, data, error, reload } = useLoad(loadPage, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, items, services, entries } = data
  const address = `/vehicles/${vehicle.id}`

  const band = (
    <div className="flex flex-col items-start gap-3.5 lg:flex-row lg:items-center lg:justify-between lg:gap-4">
      <div className="flex max-w-full flex-col items-start">
        <Button look="link" to="/" className="text-sm">
          <span aria-hidden="true">← </span>
          My vehicles
        </Button>
        <div className="mt-1 flex max-w-full flex-wrap items-center gap-x-3 gap-y-2">
          <h1 className="text-title font-semibold wrap-anywhere">
            {vehicle.make} {vehicle.model}
          </h1>
          <LicensePlate>{vehicle.license_plate}</LicensePlate>
          <div className="flex items-center gap-3">
            <span className="text-stone-600">
              {vehicle.year}, {FUEL_TYPES[vehicle.fuel_type]}
            </span>
            <Button
              look="link"
              to={`${address}/edit`}
              aria-label={`Edit ${vehicle.make} ${vehicle.model}`}
              className="text-sm"
            >
              Edit
            </Button>
          </div>
        </div>
        <TodaysMileage mileage={vehicle.mileage} />
      </div>
      <div className="flex shrink-0 gap-2.5">
        <Button to={`${address}/services/new`}>Log a service</Button>
        <Button look="second" to={`${address}/mileage/new`}>
          Enter mileage
        </Button>
      </div>
    </div>
  )

  return (
    <Layout title={band}>
      <div className="mt-2 grid gap-7 lg:grid-cols-[1.55fr_1fr] lg:gap-6">
        <Section
          title="Maintenance"
          link={
            <Button look="link" to={`${address}/items/new`} className="text-sm">
              Add an item
            </Button>
          }
        >
          <ItemList vehicle={vehicle} items={items} />
        </Section>
        <div className="space-y-7">
          <Section title="Past services">
            <ServiceList vehicleId={vehicle.id} services={services} />
          </Section>
          <Section title="Mileage entries">
            <MileageList
              vehicleId={vehicle.id}
              entries={entries}
              onDeleted={reload}
            />
          </Section>
        </div>
      </div>
    </Layout>
  )
}
