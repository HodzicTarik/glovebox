import { useNavigate, useParams } from 'react-router'
import Field from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState from '../components/PageState.jsx'
import { FUEL_TYPES } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import {
  changeVehicle,
  createVehicle,
  deleteVehicle,
  getVehicle,
} from '../services/api.js'

const readFields = (fields) => ({
  make: fields.get('make'),
  model: fields.get('model'),
  year: Number(fields.get('year')),
  fuel_type: fields.get('fuel_type'),
  license_plate: fields.get('license_plate'),
})

// vehicle: the saved values, if there are any
function VehicleFields({ vehicle }) {
  return (
    <>
      <Field
        label="Make"
        name="make"
        defaultValue={vehicle?.make}
        required
        maxLength={100}
      />
      <Field
        label="Model"
        name="model"
        defaultValue={vehicle?.model}
        required
        maxLength={100}
      />
      {/* The title is the hint that the browser shows for a wrong year. */}
      <Field
        label="Year"
        name="year"
        defaultValue={vehicle?.year}
        inputMode="numeric"
        pattern="19\d\d|20\d\d|2100"
        title="A year from 1900 to 2100"
        required
      />
      <Field
        as="select"
        label="Fuel type"
        name="fuel_type"
        defaultValue={vehicle?.fuel_type ?? ''}
        required
      >
        <option value="" disabled>
          Choose one
        </option>
        {Object.entries(FUEL_TYPES).map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </Field>
      <Field
        label="License plate"
        name="license_plate"
        defaultValue={vehicle?.license_plate}
        autoCapitalize="characters"
        required
        maxLength={20}
      />
    </>
  )
}

function AddVehicle() {
  const navigate = useNavigate()

  return (
    <Form
      title="Add a vehicle"
      backTo="/"
      onSave={(fields) => createVehicle(readFields(fields))}
      onSaved={({ id }) => navigate(`/vehicles/${id}`, { replace: true })}
    >
      <VehicleFields />
    </Form>
  )
}

function EditVehicle({ vehicleId }) {
  const navigate = useNavigate()
  const { status, data: vehicle, error, reload } = useLoad(getVehicle, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }

  return (
    <Form
      title="Edit vehicle"
      backTo={`/vehicles/${vehicle.id}`}
      onSave={(fields) => changeVehicle(vehicle.id, readFields(fields))}
      deletion={{
        label: 'Delete vehicle',
        question: `Delete ${vehicle.make} ${vehicle.model}?`,
        explanation:
          "Its mileage entries, items, past services and manual will be deleted too. This can't be undone.",
        onDelete: () => deleteVehicle(vehicle.id),
        onDeleted: () => navigate('/', { replace: true }),
      }}
    >
      <VehicleFields vehicle={vehicle} />
    </Form>
  )
}

export default function VehicleFormPage() {
  const { vehicleId } = useParams()

  return vehicleId ? <EditVehicle vehicleId={vehicleId} /> : <AddVehicle />
}
