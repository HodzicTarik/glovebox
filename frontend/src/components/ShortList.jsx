import { useState } from 'react'
import Button from './Button.jsx'
import { INSET } from './Section.jsx'

const SHORT_LENGTH = 5

// Shows the first 5 rows and a button for all of them.
// - rows: the <li> elements, with the newest first
export default function ShortList({ rows }) {
  const [isLong, setIsLong] = useState(false)
  const visibleRows = isLong ? rows : rows.slice(0, SHORT_LENGTH)

  return (
    <>
      <ul className="divide-y divide-line">{visibleRows}</ul>
      {visibleRows.length < rows.length && (
        <div className={`${INSET} border-t border-line`}>
          <Button look="second" onClick={() => setIsLong(true)}>
            Show all {rows.length}
          </Button>
        </div>
      )}
    </>
  )
}
