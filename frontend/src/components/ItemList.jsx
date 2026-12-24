import { describeLast, describeLeft, getUsedShare, sortItems } from '../items.js'
import Button from './Button.jsx'
import StatusLabel, { StatusBar } from './StatusLabel.jsx'

// Why the status of an item is unknown.
function Reason({ item, vehicleId }) {
  if (item.kind === 'expiry') return 'No expiry date'
  if (item.last_done_on === null) return 'Never done'
  return (
    <>
      We can't calculate today's mileage.{' '}
      {/* On a phone, the area to tap of the item's link reaches down to here. */}
      <Button
        look="linkInSentence"
        to={`/vehicles/${vehicleId}/mileage/new`}
        className="relative z-1 whitespace-nowrap"
      >
        Please enter it.
      </Button>
    </>
  )
}

// All of them open the edit page of the item.
function getLinkText({ kind, status, expiry_date, interval_km, interval_months }) {
  if (kind === 'expiry') {
    if (expiry_date === null) return 'Set expiry date'
    return status === 'overdue' || status === 'due_soon' ? 'Renew' : 'Edit'
  }
  const hasInterval = interval_km !== null || interval_months !== null
  return hasInterval ? 'Edit' : 'Set interval'
}

// The name and the status are in one line, and everything else is below them.
// From xl on, there are three parts next to each other: the name with the last
// line, what is left, and the status with the link.
function Item({ item, vehicle }) {
  const usedShare = getUsedShare(item, vehicle.mileage)
  const lastLine = describeLast(item)

  return (
    <li className="grid grid-cols-[1fr_auto] gap-x-4 py-4 text-sm/5.25 xl:grid-cols-[1fr_1.4fr_6.5rem] xl:grid-rows-[auto_1fr] xl:gap-x-5">
      <h3 className="mb-1 text-base/6 font-semibold wrap-anywhere xl:mb-0">
        {item.name}
      </h3>
      <div className="col-span-full text-pretty xl:col-span-1 xl:col-start-2 xl:row-span-2 xl:row-start-1 xl:pt-0.5">
        {item.status === 'unknown' && (
          <p>
            <Reason item={item} vehicleId={vehicle.id} />
          </p>
        )}
        {describeLeft(item, vehicle.mileage).map((line) => (
          <p key={line}>{line}</p>
        ))}
        {usedShare !== null && (
          <StatusBar status={item.status} share={usedShare} />
        )}
      </div>
      {lastLine && (
        <p className="col-span-full text-pretty text-stone-600 xl:col-span-1 xl:col-start-1 xl:row-start-2">
          {lastLine}
        </p>
      )}
      <div className="col-start-2 row-start-1 mb-1 flex flex-col items-end xl:col-start-3 xl:row-span-2 xl:mb-0">
        <StatusLabel status={item.status} />
        <Button
          look="link"
          to={`/vehicles/${vehicle.id}/items/${item.id}/edit`}
          aria-label={`${getLinkText(item)}: ${item.name}`}
        >
          {getLinkText(item)}
        </Button>
      </div>
    </li>
  )
}

// The maintenance items of a vehicle, with the most urgent ones first.
export default function ItemList({ vehicle, items }) {
  if (items.length === 0) {
    return <p className="py-4 text-sm text-stone-600">No items yet.</p>
  }

  return (
    <ul className="divide-y divide-sand">
      {sortItems(items).map((item) => (
        <Item key={item.id} item={item} vehicle={vehicle} />
      ))}
    </ul>
  )
}
