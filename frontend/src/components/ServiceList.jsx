import { formatDate, formatKm, formatPrice } from '../format.js'
import Button from './Button.jsx'
import { INSET, LINK_ROW } from './Section.jsx'
import ShortList from './ShortList.jsx'

// The past services of a vehicle, with the newest first.
export default function ServiceList({ vehicleId, services }) {
  if (services.length === 0) {
    return <p className={`${INSET} text-sm text-stone-600`}>No services yet.</p>
  }

  const rows = services.map(({ id, date, items, mileage, note, price }) => (
    <li key={id} className={`${LINK_ROW} flex items-start justify-between gap-4`}>
      <div>
        <h3 className="font-semibold">{formatDate(date)}</h3>
        <div className="text-sm/5.25 text-pretty wrap-anywhere text-stone-600">
          {items.length > 0 && <p>{items.map(({ name }) => name).join(', ')}</p>}
          <p>{formatKm(mileage)}</p>
          {/* The owner can write several lines. */}
          {note && <p className="whitespace-pre-line">{note}</p>}
        </div>
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1.5">
        {/* Without a price, its line stays empty, so all buttons are in line. */}
        <p className="min-h-5.5 text-label">
          {price !== null && formatPrice(price)}
        </p>
        <Button
          look="rowEdit"
          to={`/vehicles/${vehicleId}/services/${id}/edit`}
          aria-label={`Edit: service of ${formatDate(date)}`}
        >
          Edit
        </Button>
      </div>
    </li>
  ))

  return <ShortList rows={rows} />
}
