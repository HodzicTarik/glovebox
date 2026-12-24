import { useParams } from 'react-router'
import Field, { Choice, ChoiceGroup, FIELD_STYLE } from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState from '../components/PageState.jsx'
import { EntryFields, PriceField } from '../components/SharedFields.jsx'
import { readPrice } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import { createService, getItems, getVehicle } from '../services/api.js'

async function loadPage(vehicleId) {
  const [vehicle, items] = await Promise.all([
    getVehicle(vehicleId),
    getItems(vehicleId),
  ])
  return { vehicle, items }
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

export default function ServiceFormPage() {
  const { vehicleId } = useParams()
  const { status, data, error, reload } = useLoad(loadPage, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, items } = data
  const regularItems = items.filter(({ kind }) => kind === 'regular')
  const hasItems = regularItems.length > 0

  return (
    <Form
      title="Log a service"
      vehicle={vehicle}
      backTo={`/vehicles/${vehicle.id}`}
      findProblem={findProblem}
      onSave={(fields) => createService(vehicle.id, readFields(fields))}
    >
      <EntryFields lastEntry={vehicle.mileage.last_entry} />
      {hasItems ? (
        <ChoiceGroup title="What was done">
          {regularItems.map(({ id, name }) => (
            <Choice key={id} type="checkbox" name="item_ids" value={id}>
              {name}
            </Choice>
          ))}
        </ChoiceGroup>
      ) : (
        <p className="mt-3.5 text-stone-600">
          This vehicle has no regular items. Write in the note what was done.
        </p>
      )}
      <PriceField label="Price in EUR" hint="Optional" name="price" />
      <Field
        as="textarea"
        label="Note"
        hint={hasItems ? 'Optional, if at least one item is ticked' : undefined}
        name="note"
        rows={3}
        maxLength={2000}
        className={`${FIELD_STYLE} block py-2`}
      />
    </Form>
  )
}
