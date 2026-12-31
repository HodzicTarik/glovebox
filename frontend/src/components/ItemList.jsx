import { describeLast, describeLeft, getUsedShare, sortItems } from '../items.js'
import Button from './Button.jsx'
import { INSET, LINK_ROW } from './Section.jsx'
import StatusLabel, { StatusBar } from './StatusLabel.jsx'

// Why the status of an item is unknown.
function Reason({ item, vehicleId }) {
  if (item.kind === 'expiry') return 'No expiry date'
  if (item.last_done_on === null) return 'Never done'
  return (
    <>
      We can't calculate today's mileage.{' '}
      {/* It lies above the link of the item, which covers the whole row. */}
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

// The status and the button are on the right, and everything else is on the left.
// From xl on, there are three parts next to each other: the name with the last
// line, what is left, and the status with the button. The last row of the grid
// takes the space that is left, so the lines of an item stay together.
function Item({ item, vehicle }) {
  const usedShare = getUsedShare(item, vehicle.mileage)
  const lastLine = describeLast(item)
  const linkText = getLinkText(item)

  return (
    <li
      className={`${LINK_ROW} grid grid-cols-[1fr_auto] grid-rows-[auto_auto_1fr] gap-x-4 text-sm/5.25 xl:grid-cols-[1fr_1.4fr_8rem] xl:grid-rows-[auto_1fr] xl:gap-x-5`}
    >
      <h3 className="mb-1 text-base/6 font-semibold wrap-anywhere xl:mb-0">
        {item.name}
      </h3>
      <div className="col-start-1 text-pretty xl:col-start-2 xl:row-span-2 xl:row-start-1 xl:pt-0.5">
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
        <p className="col-start-1 text-pretty text-stone-600 xl:row-start-2">
          {lastLine}
        </p>
      )}
      <div className="col-start-2 row-span-3 row-start-1 flex flex-col items-end gap-1.5 xl:col-start-3 xl:row-span-2">
        <StatusLabel status={item.status} />
        <Button
          look={linkText === 'Edit' ? 'rowEdit' : 'rowTodo'}
          to={`/vehicles/${vehicle.id}/items/${item.id}/edit`}
          aria-label={`${linkText}: ${item.name}`}
        >
          {linkText}
        </Button>
      </div>
    </li>
  )
}

// The maintenance items of a vehicle, with the most urgent ones first.
export default function ItemList({ vehicle, items }) {
  if (items.length === 0) {
    return <p className={`${INSET} text-sm text-stone-600`}>No items yet.</p>
  }

  return (
    <ul className="divide-y divide-line">
      {sortItems(items).map((item) => (
        <Item key={item.id} item={item} vehicle={vehicle} />
      ))}
    </ul>
  )
}
