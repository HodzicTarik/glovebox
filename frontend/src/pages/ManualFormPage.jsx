import { useParams } from 'react-router'
import Field, { FIELD_STYLE } from '../components/Field.jsx'
import Form from '../components/Form.jsx'
import Layout from '../components/Layout.jsx'
import PageState from '../components/PageState.jsx'
import { useLoad } from '../hooks/useLoad.js'
import {
  deleteManual,
  getManual,
  getVehicle,
  uploadManual,
} from '../services/api.js'

// The same limit as in the API.
const MAX_FILE_SIZE = 50 * 1024 * 1024

// The names in the order of the form.
const LANGUAGES = {
  en: 'English',
  bs: 'Bosnian/Croatian/Serbian',
  de: 'German',
}

// The browser's button in the field looks like the second button of the app.
const FILE_FIELD_STYLE = `${FIELD_STYLE} py-1.25 pl-1.25 text-sm file:mr-3 file:min-h-8 file:cursor-pointer file:rounded-lg file:border file:border-caramel/40 file:bg-sand file:px-4 file:font-semibold file:transition-colors hover:file:bg-line lg:py-1 lg:pl-1`

async function loadForm(vehicleId) {
  const [vehicle, manual] = await Promise.all([
    getVehicle(vehicleId),
    getManual(vehicleId),
  ])
  return { vehicle, manual }
}

const findProblem = (fields) =>
  fields.get('file').size > MAX_FILE_SIZE
    ? 'The file is larger than 50 MB.'
    : null

export default function ManualFormPage() {
  const { vehicleId } = useParams()
  const { status, data, error, reload } = useLoad(loadForm, vehicleId)

  if (status !== 'loaded') {
    return (
      <Layout>
        <PageState status={status} error={error} onRetry={reload} />
      </Layout>
    )
  }
  const { vehicle, manual } = data

  return (
    <Form
      title={manual ? 'Change manual' : 'Add manual'}
      vehicle={vehicle}
      backTo={`/vehicles/${vehicle.id}`}
      findProblem={findProblem}
      onSave={(fields) => uploadManual(vehicle.id, fields)}
      deletion={
        manual && {
          label: 'Delete manual',
          question: 'Delete the manual?',
          explanation: `${manual.file_name} will be deleted, and you can't ask questions about it anymore.`,
          onDelete: () => deleteManual(vehicle.id),
        }
      }
    >
      <Field
        label="PDF"
        hint={`${
          manual ? `The new file replaces ${manual.file_name}. ` : ''
        }At most 50 MB and 1,000 pages. A scan without text doesn't work.`}
        name="file"
        type="file"
        accept=".pdf,application/pdf"
        className={FILE_FIELD_STYLE}
        required
      />
      <Field
        as="select"
        label="Language of the manual"
        name="language"
        defaultValue={manual?.language ?? ''}
        required
      >
        <option value="" disabled>
          Choose one
        </option>
        {Object.entries(LANGUAGES).map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </Field>
      <p className="mt-4 text-sm text-stone-600">
        The text of the manual and your questions are sent to Google Gemini.
        Google can use them to improve its products.
      </p>
    </Form>
  )
}
