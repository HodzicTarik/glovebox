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
    <div>
      <h2 className="sr-only">Today's mileage</h2>
      <p className="text-title font-bold">{formatTodaysMileage(mileage)}</p>
      {last_entry && (
        <p className="mt-1 text-sm/5.25 text-stone-600">
          {is_estimated && 'Estimated. '}
          {formatLastEntry(last_entry)}
        </p>
      )}
    </div>
  )
}

// A white area with its title above it.
// - link: stands on the right in the line of the title
// - hint: a sentence below the title
function Section({ title, link, hint, children }) {
  return (
    <section>
      <div className="mb-3.5">
        <div className="flex items-baseline justify-between gap-4">
          <h2 className="text-heading font-bold">{title}</h2>
          {link}
        </div>
        {hint && (
          <p className="mt-0.5 text-sm/5.25 text-pretty text-stone-600">{hint}</p>
        )}
      </div>
      <div className="rounded-xl bg-white px-4 py-0.5 lg:px-6 lg:py-1.5">{children}</div>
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
    <>
      <div className="flex">
        <Button look="link" to="/" className="text-sm/5.25">
          <span aria-hidden="true">← </span>
          My vehicles
        </Button>
      </div>
      <div className="mt-0.75 grid gap-x-6 gap-y-2.5 lg:mt-1.25 lg:grid-cols-[1fr_1fr_auto]">
        <div>
          <div className="flex flex-wrap items-center gap-x-3.5 gap-y-2">
            <h1 className="text-title font-bold wrap-anywhere">
              {vehicle.make} {vehicle.model}
            </h1>
            <LicensePlate>{vehicle.license_plate}</LicensePlate>
          </div>
          <div className="mt-0.5 flex gap-2 text-label">
            <span className="text-stone-600">
              {vehicle.year}, {FUEL_TYPES[vehicle.fuel_type]}
            </span>
            <Button
              look="link"
              to={`${address}/edit`}
              aria-label={`Edit ${vehicle.make} ${vehicle.model}`}
            >
              Edit
            </Button>
          </div>
        </div>
        <TodaysMileage mileage={vehicle.mileage} />
        <div className="mt-0.5 flex gap-2.5 lg:mt-0 lg:self-center">
          <Button to={`${address}/services/new`}>Log a service</Button>
          <Button look="second" to={`${address}/mileage/new`}>
            Enter mileage
          </Button>
        </div>
      </div>
    </>
  )

  return (
    <Layout title={band}>
      <div className="grid gap-8 lg:mt-1 lg:grid-cols-[2fr_1fr]">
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
        <div className="space-y-8">
          <Section title="Past services">
            <ServiceList vehicleId={vehicle.id} services={services} />
          </Section>
          <Section
            title="Mileage entries"
            hint="The mileage of a service is listed with the service."
          >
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
