import { useParams } from 'react-router'
import Field from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState from '../components/PageState.jsx'
import { FIRST_DATE, formatLastEntry, getToday } from '../format.js'
import { useLoad } from '../hooks/useLoad.js'
import { enterMileage, getVehicle } from '../services/api.js'

export default function MileageFormPage() {
  const { vehicleId } = useParams()
  const { status, data: vehicle, error, reload } = useLoad(getVehicle, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { last_entry } = vehicle.mileage

  function save(fields) {
    return enterMileage(vehicle.id, {
      date: fields.get('date'),
      mileage: Number(fields.get('mileage')),
    })
  }

  return (
    <Form
      title="Enter mileage"
      vehicle={vehicle}
      backTo={`/vehicles/${vehicle.id}`}
      onSave={save}
    >
      <Field
        label="Date"
        hint="If there is already an entry for this date, it is replaced."
        name="date"
        type="date"
        defaultValue={getToday()}
        min={FIRST_DATE}
        max={getToday()}
        required
      />
      {/* Not a number field, because that one reads 84.000 as 84. */}
      <Field
        label="Mileage in km"
        hint={last_entry ? formatLastEntry(last_entry) : 'No mileage yet'}
        name="mileage"
        inputMode="numeric"
        autoComplete="off"
        pattern="\d{1,7}"
        title="Only digits, for example 84800"
        required
      />
    </Form>
  )
}
