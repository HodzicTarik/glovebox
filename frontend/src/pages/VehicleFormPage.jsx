import Field from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import { FUEL_TYPES } from '../format.js'
import { createVehicle } from '../services/api.js'

function save(fields) {
  return createVehicle({
    make: fields.get('make'),
    model: fields.get('model'),
    year: Number(fields.get('year')),
    fuel_type: fields.get('fuel_type'),
    license_plate: fields.get('license_plate'),
  })
}

export default function VehicleFormPage() {
  return (
    <Form title="Add a vehicle" backTo="/" onSave={save}>
      <Field label="Make" name="make" required maxLength={100} />
      <Field label="Model" name="model" required maxLength={100} />
      {/* The title is the hint that the browser shows for a wrong year. */}
      <Field
        label="Year"
        name="year"
        inputMode="numeric"
        pattern="19\d\d|20\d\d|2100"
        title="A year from 1900 to 2100"
        required
      />
      <Field as="select" label="Fuel type" name="fuel_type" defaultValue="" required>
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
        autoCapitalize="characters"
        required
        maxLength={20}
      />
    </Form>
  )
}
