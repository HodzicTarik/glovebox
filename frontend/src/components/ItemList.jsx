import { describeItem, sortItems } from '../items.js'
import Button from './Button.jsx'
import StatusLabel from './StatusLabel.jsx'

// Why the status of an item is unknown.
function Reason({ item, vehicleId }) {
  if (item.kind === 'expiry') return 'No expiry date'
  if (item.last_done_on === null) return 'Never done'
  return (
    <>
      We can't calculate today's mileage.{' '}
      <Button look="linkInSentence" to={`/vehicles/${vehicleId}/mileage/new`}>
        Please enter it.
      </Button>
    </>
  )
}

// The maintenance items of a vehicle, with the most urgent ones first.
export default function ItemList({ vehicle, items }) {
  if (items.length === 0) {
    return <p className="py-3.5 text-sm text-stone-600">No items yet.</p>
  }

  return (
    <ul className="divide-y divide-sand">
      {sortItems(items).map((item) => (
        <li
          key={item.id}
          className="flex items-start justify-between gap-4 py-3.5"
        >
          <div>
            <h3 className="font-semibold wrap-anywhere">{item.name}</h3>
            <div className="text-sm/5.25 text-pretty text-stone-600">
              {item.status === 'unknown' && (
                <p>
                  <Reason item={item} vehicleId={vehicle.id} />
                </p>
              )}
              {describeItem(item, vehicle.mileage).map((line) => (
                <p key={line}>{line}</p>
              ))}
            </div>
          </div>
          <StatusLabel status={item.status} />
        </li>
      ))}
    </ul>
  )
}
