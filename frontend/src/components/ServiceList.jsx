import { formatDate, formatKm, formatPrice } from '../format.js'
import ShortList from './ShortList.jsx'

// The past services of a vehicle, with the newest first.
export default function ServiceList({ services }) {
  if (services.length === 0) {
    return <p className="py-3.5 text-sm text-stone-600">No services yet.</p>
  }

  const rows = services.map(({ id, date, items, mileage, note, price }) => (
    <li key={id} className="flex items-start justify-between gap-4 py-3.5">
      <div>
        <h3 className="font-semibold">{formatDate(date)}</h3>
        <div className="text-sm/5.25 text-pretty wrap-anywhere text-stone-600">
          {items.length > 0 && <p>{items.map(({ name }) => name).join(', ')}</p>}
          <p>{formatKm(mileage)}</p>
          {/* The owner can write several lines. */}
          {note && <p className="whitespace-pre-line">{note}</p>}
        </div>
      </div>
      {price !== null && <p className="shrink-0">{formatPrice(price)}</p>}
    </li>
  ))

  return <ShortList rows={rows} />
}
