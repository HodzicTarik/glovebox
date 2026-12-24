// The order of maintenance items, their lines and how much of an interval is used.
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

// Returns the lines about what is left of an item, at most two.
// - mileage: the field of the vehicle
export function describeLeft(item, mileage) {
  const lines = []
  if (item.days_left !== null) lines.push(describeDays(item))
  if (item.due_mileage !== null) lines.push(describeKm(item, mileage))
  return lines
}

// Returns when a regular item was last done or what an expiry item last cost.
// Null if it isn't known.
export function describeLast({ last_done_on, last_done_mileage, last_price }) {
  if (last_done_on !== null) {
    return `Last done ${formatDate(last_done_on)} at ${formatKm(last_done_mileage)}`
  }
  return last_price === null ? null : `Last price ${formatPrice(last_price)}`
}

// Reads dates without a time as UTC, where every day has 24 hours.
const countDays = (from, to) =>
  (Date.parse(to) - Date.parse(from)) / (24 * 60 * 60 * 1000)

// Returns how much of the interval of an item is used, from 0 to 1. With two
// intervals, the higher share counts. Null if it can't be calculated.
// - mileage: the field of the vehicle
export function getUsedShare(item, mileage) {
  const { kind, status, last_done_on, last_done_mileage, due_mileage } = item
  if (kind === 'expiry' || status === 'unknown' || status === 'none') return null

  const shares = []
  if (item.days_left !== null) {
    shares.push(1 - item.days_left / countDays(last_done_on, item.due_date))
  }
  if (due_mileage !== null) {
    // Without today's mileage, the last entry decides, as for the status.
    const today = mileage.today ?? mileage.last_entry.mileage
    shares.push((today - last_done_mileage) / (due_mileage - last_done_mileage))
  }
  return Math.min(1, Math.max(...shares))
}
