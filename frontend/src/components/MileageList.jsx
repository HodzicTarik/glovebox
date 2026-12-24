import { useState } from 'react'
import { formatDate, formatKm } from '../format.js'
import { deleteMileageEntry } from '../services/api.js'
import Button from './Button.jsx'
import ConfirmDialog from './ConfirmDialog.jsx'
import ShortList from './ShortList.jsx'

// The mileage entries of a vehicle.
// - onDeleted: runs after an entry was deleted
export default function MileageList({ vehicleId, entries, onDeleted }) {
  const [entryToDelete, setEntryToDelete] = useState(null)

  if (entries.length === 0) {
    return (
      <p className="py-3.5 text-sm text-stone-600">
        No entries yet. The mileage of a service is saved with the service.
      </p>
    )
  }

  const rows = entries.map((entry) => (
    <li
      key={entry.id}
      className="flex items-baseline justify-between gap-4 py-3.5"
    >
      <p>
        <span className="mr-2 font-semibold">{formatKm(entry.mileage)}</span>
        <span className="text-sm text-stone-600">{formatDate(entry.date)}</span>
      </p>
      <Button
        look="deleteLink"
        onClick={() => setEntryToDelete(entry)}
        className="text-sm"
        aria-label={`Delete ${formatKm(entry.mileage)} on ${formatDate(entry.date)}`}
      >
        Delete
      </Button>
    </li>
  ))

  return (
    <>
      <ShortList rows={rows} />
      {entryToDelete && (
        <ConfirmDialog
          question="Delete this mileage entry?"
          explanation={`${formatKm(entryToDelete.mileage)} on ${formatDate(entryToDelete.date)} will be deleted.`}
          onDelete={() => deleteMileageEntry(vehicleId, entryToDelete.id)}
          onDeleted={() => {
            setEntryToDelete(null)
            onDeleted()
          }}
          onClose={() => setEntryToDelete(null)}
        />
      )}
    </>
  )
}
