import { useParams } from 'react-router'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState from '../components/PageState.jsx'
import { EntryFields } from '../components/SharedFields.jsx'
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
      <EntryFields
        lastEntry={vehicle.mileage.last_entry}
        dateHint="If there is already an entry for this date, it is replaced."
      />
    </Form>
  )
}
