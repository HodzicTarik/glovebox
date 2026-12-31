// Fields that several forms have, so their limits are only written once. The
// titles are the hints that the browser shows for a wrong value.
import { useState } from 'react'
import { FIRST_DATE, formatKm, formatLastEntry, getToday } from '../format.js'
import Field from './Field.jsx'

// More than this above the last entry is probably a typo.
const MAX_KM_ABOVE_LAST_ENTRY = 10_000

// The date and the mileage of a mileage entry or a service.
// - entry: the saved values, if there are any
// - lastEntry: the field of the vehicle, null if there is none
export function EntryFields({ entry, lastEntry, dateHint }) {
  const [mileage, setMileage] = useState(entry?.mileage)
  // Without a last entry or with something that isn't a number, this is false.
  const isTooHigh =
    Number(mileage) > lastEntry?.mileage + MAX_KM_ABOVE_LAST_ENTRY

  return (
    <>
      <Field
        label="Date"
        hint={dateHint}
        name="date"
        type="date"
        defaultValue={entry?.date ?? getToday()}
        min={FIRST_DATE}
        max={getToday()}
        required
      />
      {/* Not a number field, because that one reads 84.000 as 84. */}
      <Field
        label="Mileage in km"
        hint={lastEntry ? formatLastEntry(lastEntry) : 'No mileage yet'}
        warning={
          isTooHigh
            ? `This is more than ${formatKm(MAX_KM_ABOVE_LAST_ENTRY)} above the last entry. Please check it.`
            : null
        }
        name="mileage"
        defaultValue={entry?.mileage}
        onChange={(event) => setMileage(event.target.value)}
        inputMode="numeric"
        autoComplete="off"
        pattern="\d{1,7}"
        title="Only digits, for example 84800"
        required
      />
    </>
  )
}

// Its value is read with readPrice. All props go to the field.
export function PriceField(props) {
  return (
    <Field
      inputMode="decimal"
      autoComplete="off"
      pattern="\d{1,8}([.,]\d{1,2})?"
      title="Only digits, with a dot or a comma for cents, for example 62.50"
      {...props}
    />
  )
}
