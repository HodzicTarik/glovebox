import { useEffect, useState } from 'react'
import { getManual, prepareManual } from '../services/api.js'
import Button from './Button.jsx'
import Section from './Section.jsx'

const SECONDS_BETWEEN_CHECKS = 10

// The state of the manual, which changes while the API prepares the pages.
function useManual(vehicleId, loadedManual) {
  const [manual, setManual] = useState(loadedManual)
  const isPreparing = manual !== null && manual.is_preparing

  useEffect(() => {
    if (!isPreparing) return
    // An answer that comes after the page was left is ignored.
    let isCurrent = true
    const timer = setInterval(() => {
      getManual(vehicleId).then(
        (newManual) => isCurrent && setManual(newManual),
        // The next check comes soon, so the old state stays until then.
        () => {},
      )
    }, SECONDS_BETWEEN_CHECKS * 1000)
    return () => {
      isCurrent = false
      clearInterval(timer)
    }
  }, [vehicleId, isPreparing])

  return [manual, setManual]
}

// Which pages of the manual are ready, as long as some are missing.
function Progress({ vehicleId, manual, onChange }) {
  const [isStarting, setIsStarting] = useState(false)
  const [hasFailed, setHasFailed] = useState(false)
  const { page_count, ready_page_count, is_preparing } = manual

  async function start() {
    setIsStarting(true)
    setHasFailed(false)
    try {
      onChange(await prepareManual(vehicleId))
    } catch (error) {
      // 404 means that the manual was deleted in the meantime.
      if (error.status === 404) onChange(null)
      else setHasFailed(true)
    }
    setIsStarting(false)
  }

  return (
    <>
      <p className="text-sm/5.25 text-stone-600">
        {is_preparing
          ? `${ready_page_count} of ${page_count} pages ready. You can already ask questions.`
          : `Preparing stopped at ${ready_page_count} of ${page_count} pages.`}
      </p>
      {hasFailed && (
        <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
          We can't reach the server. Please try again.
        </p>
      )}
      {!is_preparing && (
        <Button
          look="second"
          onClick={start}
          disabled={isStarting}
          className="mt-4"
        >
          Continue preparing
        </Button>
      )}
    </>
  )
}

// The area for the manual of a vehicle.
// - loadedManual: the manual when the page was opened, or null
export default function ManualSection({ vehicleId, loadedManual }) {
  const [manual, setManual] = useManual(vehicleId, loadedManual)

  const link = (
    <Button
      look="link"
      to={`/vehicles/${vehicleId}/manual`}
      className="text-sm"
      aria-label={manual ? 'Change manual' : undefined}
    >
      {manual ? 'Change' : 'Add manual'}
    </Button>
  )

  return (
    <Section title="Manual" link={link}>
      {manual ? (
        <div className="py-4">
          <h3 className="font-semibold wrap-anywhere">{manual.file_name}</h3>
          {manual.ready_page_count < manual.page_count && (
            <Progress
              vehicleId={vehicleId}
              manual={manual}
              onChange={setManual}
            />
          )}
        </div>
      ) : (
        <p className="py-4 text-sm text-stone-600">
          No manual yet. Add it as a PDF and ask questions about your car.
        </p>
      )}
    </Section>
  )
}
