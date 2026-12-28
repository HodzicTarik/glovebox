// How values of the API look in the app.

// Fixed names, because the browser's British format writes "Sept".
const MONTHS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
]

const NUMBER = new Intl.NumberFormat('en-US')
const EUR = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'EUR' })

// The Swedish format is the one of the API and of date fields: 2026-12-24.
const API_DATE = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Sarajevo' })

// The names in the order of the form.
export const FUEL_TYPES = {
  petrol: 'Petrol',
  diesel: 'Diesel',
  hybrid: 'Hybrid',
  electric: 'Electric',
  lpg: 'LPG',
  cng: 'CNG',
  other: 'Other',
}

// The first date that a form accepts. If someone types only 27 as the year,
// browsers read it as the year 27, and the API would save it.
export const FIRST_DATE = '1900-01-01'

// Today's date as the API sees it, for example 2026-12-24.
export const getToday = () => API_DATE.format(new Date())

// 2026-12-24 becomes 24 Dec 2026.
export function formatDate(date) {
  const [year, month, day] = date.split('-').map(Number)
  return `${day} ${MONTHS[month - 1]} ${year}`
}

// 84800 becomes 84,800 km. \u00a0 is a space that keeps both in the same line.
export const formatKm = (km) => `${NUMBER.format(km)}\u00a0km`

// "189.90" becomes €189.90.
export const formatPrice = (price) => EUR.format(price)

// Reads a price that was typed with a dot or a comma. An empty one is null.
export const readPrice = (text) => text.replace(',', '.') || null

// Changes the dates in a sentence of the API, keeps each number and its km in the
// same line, and adds the period if there is none.
export const formatSentence = (sentence) =>
  sentence
    .replace(/\d{4}-\d{2}-\d{2}/g, formatDate)
    .replace(/(\d) km/g, '$1\u00a0km')
    .replace(/\.?$/, '.')

export const formatLastEntry = ({ mileage, date }) =>
  `Last entry: ${formatKm(mileage)} on ${formatDate(date)}`

// Gets the field mileage of a vehicle.
export function formatTodaysMileage({ last_entry, today, is_estimated }) {
  if (!last_entry) return 'No mileage yet'
  if (today === null) return "We can't calculate today's mileage. Please enter it."
  return is_estimated ? `About ${formatKm(today)}` : formatKm(today)
}
