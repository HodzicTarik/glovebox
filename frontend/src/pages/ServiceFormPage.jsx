import { useParams } from 'react-router'
import Field, { Choice, ChoiceGroup, FIELD_STYLE } from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState, { NotFound } from '../components/PageState.jsx'
import { EntryFields, PriceField } from '../components/SharedFields.jsx'
import { formatDate, readPrice } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import {
  changeService,
  createService,
  deleteService,
  getItems,
  getServices,
  getVehicle,
} from '../services/api.js'

async function loadAddPage(vehicleId) {
  const [vehicle, items] = await Promise.all([
    getVehicle(vehicleId),
    getItems(vehicleId),
  ])
  return { vehicle, items }
}

async function loadEditPage(vehicleId) {
  const [vehicle, items, services] = await Promise.all([
    getVehicle(vehicleId),
    getItems(vehicleId),
    getServices(vehicleId),
  ])
  return { vehicle, items, services }
}

// A note with only spaces counts as no note, like in the API.
const readFields = (fields) => ({
  date: fields.get('date'),
  mileage: Number(fields.get('mileage')),
  price: readPrice(fields.get('price')),
  note: fields.get('note').trim() || null,
  item_ids: fields.getAll('item_ids').map(Number),
})

function findProblem(fields) {
  const { note, item_ids } = readFields(fields)
  if (note || item_ids.length > 0) return null
  return 'Tick at least one item or write a note.'
}

// - items: all current items of the vehicle
// - service: the saved values, if there are any
function ServiceFields({ vehicle, items, service }) {
  const doneItems = service?.items ?? []
  const choices = [
    ...items.filter(({ kind }) => kind === 'regular'),
    // Without them, saving would remove them from this service.
    ...doneItems.filter(({ is_deleted }) => is_deleted),
  ]
  const hasChoices = choices.length > 0

  return (
    <>
      <EntryFields entry={service} lastEntry={vehicle.mileage.last_entry} />
      {hasChoices ? (
        <ChoiceGroup title="What was done">
          {choices.map(({ id, name, is_deleted }) => (
            <Choice
              key={id}
              type="checkbox"
              name="item_ids"
              value={id}
              defaultChecked={doneItems.some((item) => item.id === id)}
            >
              {name}
              {is_deleted && <span className="text-stone-600"> (deleted)</span>}
            </Choice>
          ))}
        </ChoiceGroup>
      ) : (
        <p className="mt-3.5 text-stone-600">
          This vehicle has no regular items. Write in the note what was done.
        </p>
      )}
      <PriceField
        label="Price in EUR"
        hint="Optional"
        name="price"
        defaultValue={service?.price}
      />
      <Field
        as="textarea"
        label="Note"
        hint={
          hasChoices ? 'Optional, if at least one item is ticked' : undefined
        }
        name="note"
        defaultValue={service?.note}
        rows={3}
        maxLength={2000}
        className={`${FIELD_STYLE} block py-2`}
      />
    </>
  )
}

function AddService({ vehicleId }) {
  const { status, data, error, reload } = useLoad(loadAddPage, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, items } = data

  return (
    <Form
      title="Log a service"
      vehicle={vehicle}
      backTo={`/vehicles/${vehicle.id}`}
      findProblem={findProblem}
      onSave={(fields) => createService(vehicle.id, readFields(fields))}
    >
      <ServiceFields vehicle={vehicle} items={items} />
    </Form>
  )
}

function EditService({ vehicleId, serviceId }) {
  const { status, data, error, reload } = useLoad(loadEditPage, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, items, services } = data
  const address = `/vehicles/${vehicle.id}`
  const service = services.find(({ id }) => String(id) === serviceId)

  if (!service) {
    return (
      <Layout>
        <NotFound what="service" to={address}>
          {vehicle.make} {vehicle.model}
        </NotFound>
      </Layout>
    )
  }

  return (
    <Form
      title="Edit service"
      vehicle={vehicle}
      backTo={address}
      findProblem={findProblem}
      onSave={(fields) =>
        changeService(vehicle.id, service.id, readFields(fields))
      }
      onNotFound={reload}
      deletion={{
        label: 'Delete service',
        question: 'Delete this service?',
        explanation: `The service of ${formatDate(service.date)} will be deleted. What is due is calculated from the services that are left.`,
        onDelete: () => deleteService(vehicle.id, service.id),
      }}
    >
      <ServiceFields vehicle={vehicle} items={items} service={service} />
    </Form>
  )
}

export default function ServiceFormPage() {
  const { vehicleId, serviceId } = useParams()

  // The key makes the page start again if the browser goes from one service
  // straight to another, as on the page of an item.
  return serviceId ? (
    <EditService key={serviceId} vehicleId={vehicleId} serviceId={serviceId} />
  ) : (
    <AddService vehicleId={vehicleId} />
  )
}
