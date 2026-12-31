import { useState } from 'react'
import { useParams } from 'react-router'
import Field, { Choice, ChoiceGroup } from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState, { NotFound } from '../components/PageState.jsx'
import { PriceField } from '../components/SharedFields.jsx'
import { FIRST_DATE, readPrice } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import {
  changeItem,
  createItem,
  deleteItem,
  getItems,
  getVehicle,
} from '../services/api.js'

const KINDS = {
  regular: 'Regular, with an interval',
  expiry: 'Expiry, with a date',
}

async function loadEditPage(vehicleId) {
  const [vehicle, items] = await Promise.all([
    getVehicle(vehicleId),
    getItems(vehicleId),
  ])
  return { vehicle, items }
}

const readNumber = (text) => (text ? Number(text) : null)

// The API refuses fields of the other kind. An empty field removes the value.
function readFields(fields, kind) {
  const name = fields.get('name')
  if (kind === 'regular') {
    return {
      name,
      kind,
      interval_km: readNumber(fields.get('interval_km')),
      interval_months: readNumber(fields.get('interval_months')),
    }
  }
  return {
    name,
    kind,
    expiry_date: fields.get('expiry_date'),
    last_price: readPrice(fields.get('last_price')),
  }
}

// Without autoComplete, browsers suggest the name of the owner.
// - item: the saved values, if there are any
function NameField({ item }) {
  return (
    <Field
      label="Name"
      name="name"
      defaultValue={item?.name}
      autoComplete="off"
      required
      maxLength={100}
    />
  )
}

// The titles are the hints that the browser shows for a wrong value.
function KindFields({ kind, item }) {
  if (kind === 'regular') {
    return (
      <>
        <Field
          label="Interval in kilometers"
          name="interval_km"
          defaultValue={item?.interval_km}
          inputMode="numeric"
          autoComplete="off"
          pattern="[1-9]\d{0,5}|1000000"
          title="Only digits, from 1 to 1000000, for example 15000"
        />
        <Field
          label="Interval in months"
          hint="Fill in one or both. Whichever comes first counts."
          name="interval_months"
          defaultValue={item?.interval_months}
          inputMode="numeric"
          autoComplete="off"
          pattern="[1-9]\d?|[1-5]\d\d|600"
          title="Only digits, from 1 to 600, for example 12"
        />
      </>
    )
  }
  return (
    <>
      {/* Without a maximum, the browser accepts years with six digits. */}
      <Field
        label="Expiry date"
        name="expiry_date"
        type="date"
        defaultValue={item?.expiry_date}
        min={FIRST_DATE}
        max="9999-12-31"
        required
      />
      <PriceField
        label="Last price in EUR"
        hint="Optional"
        name="last_price"
        defaultValue={item?.last_price}
      />
    </>
  )
}

function AddItem({ vehicleId }) {
  const { status, data: vehicle, error, reload } = useLoad(getVehicle, vehicleId)
  const [kind, setKind] = useState('regular')

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }

  return (
    <Form
      title="Add an item"
      vehicle={vehicle}
      backTo={`/vehicles/${vehicle.id}`}
      onSave={(fields) => createItem(vehicle.id, readFields(fields, kind))}
    >
      <NameField />
      <ChoiceGroup title="Kind">
        {Object.entries(KINDS).map(([value, name]) => (
          <Choice
            key={value}
            type="radio"
            name="kind"
            value={value}
            checked={kind === value}
            onChange={() => setKind(value)}
          >
            {name}
          </Choice>
        ))}
      </ChoiceGroup>
      {/* Without the key, React reuses an input with what was typed in it. */}
      <KindFields key={kind} kind={kind} />
    </Form>
  )
}

function EditItem({ vehicleId, itemId }) {
  const { status, data, error, reload } = useLoad(loadEditPage, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, items } = data
  const address = `/vehicles/${vehicle.id}`
  const item = items.find(({ id }) => String(id) === itemId)

  if (!item) {
    return (
      <Layout>
        <NotFound what="item" to={address}>
          {vehicle.make} {vehicle.model}
        </NotFound>
      </Layout>
    )
  }

  return (
    <Form
      title="Edit item"
      vehicle={vehicle}
      backTo={address}
      onSave={(fields) =>
        changeItem(vehicle.id, item.id, readFields(fields, item.kind))
      }
      onNotFound={reload}
      deletion={{
        label: 'Delete item',
        question: `Delete ${item.name}?`,
        explanation:
          "There won't be reminders for it anymore. Past services stay.",
        onDelete: () => deleteItem(vehicle.id, item.id),
      }}
    >
      <NameField item={item} />
      <KindFields kind={item.kind} item={item} />
    </Form>
  )
}

export default function ItemFormPage() {
  const { vehicleId, itemId } = useParams()

  // The browser can go from one item straight to another. The key makes the
  // page start again then, with the values of the other one.
  return itemId ? (
    <EditItem key={itemId} vehicleId={vehicleId} itemId={itemId} />
  ) : (
    <AddItem vehicleId={vehicleId} />
  )
}
