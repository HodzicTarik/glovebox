// The order of maintenance items and the lines below their names.
import { formatDate, formatKm, formatPrice } from './format.js'

// The most urgent ones come first.
const STATUS_ORDER = ['overdue', 'due_soon', 'unknown', 'none', 'ok']

// Items with the same status keep the order of the API.
export const sortItems = (items) =>
  STATUS_ORDER.flatMap((status) => items.filter((item) => item.status === status))

const formatDays = (days) => (days === 1 ? '1 day' : `${days} days`)

function describeDays({ kind, days_left, due_date }) {
  const date = formatDate(due_date)
  if (kind === 'expiry') {
    if (days_left > 0) return `${formatDays(days_left)} left, expires ${date}`
    if (days_left === 0) return 'Expires today'
    return `Expired ${formatDays(-days_left)} ago, on ${date}`
  }
  if (days_left > 0) return `${formatDays(days_left)} left, due ${date}`
  if (days_left === 0) return 'Due today'
  return `${formatDays(-days_left)} overdue, was due ${date}`
}

function describeKm({ km_left, due_mileage, is_estimated }, mileage) {
  const due = formatKm(due_mileage)
  // Today's mileage can't be calculated, but the last entry can be past it.
  if (km_left === null) {
    const isPast = mileage.last_entry?.mileage > due_mileage
    return isPast ? `Was due at ${due}` : `Due at ${due}`
  }
  const start = mileage.is_estimated ? 'About ' : ''
  const end = is_estimated ? ' (estimated)' : ''
  return km_left < 0
    ? `${start}${formatKm(-km_left)} overdue, was due at ${due}${end}`
    : `${start}${formatKm(km_left)} left, due at ${due}${end}`
}

// Returns the lines that apply to an item.
// - mileage: the field of the vehicle
export function describeItem(item, mileage) {
  const lines = []
  if (item.days_left !== null) lines.push(describeDays(item))
  if (item.due_mileage !== null) lines.push(describeKm(item, mileage))
  if (item.last_done_on !== null) {
    const date = formatDate(item.last_done_on)
    lines.push(`Last done ${date} at ${formatKm(item.last_done_mileage)}`)
  }
  if (item.last_price !== null) {
    lines.push(`Last price ${formatPrice(item.last_price)}`)
  }
  return lines
}
