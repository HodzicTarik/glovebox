import { useState } from 'react'
import Button from './Button.jsx'

const SHORT_LENGTH = 5

// Shows the first 5 rows and a button for all of them.
// - rows: the <li> elements, with the newest first
export default function ShortList({ rows }) {
  const [isLong, setIsLong] = useState(false)
  const visibleRows = isLong ? rows : rows.slice(0, SHORT_LENGTH)

  return (
    <>
      <ul className="divide-y divide-sand">{visibleRows}</ul>
      {visibleRows.length < rows.length && (
        <Button look="second" onClick={() => setIsLong(true)} className="mb-3.5">
          Show all {rows.length}
        </Button>
      )}
    </>
  )
}
