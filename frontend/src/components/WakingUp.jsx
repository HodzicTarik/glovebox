import { useEffect, useState } from 'react'

const SECONDS_BEFORE_SENTENCE = 5

// Explains a long wait: the free server sleeps after 15 minutes without a request.
// Show it only while a call is running, because it counts from when it appears.
export default function WakingUp() {
  const [isSlow, setIsSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setIsSlow(true), SECONDS_BEFORE_SENTENCE * 1000)
    return () => clearTimeout(timer)
  }, [])

  // The empty element is there from the start. Otherwise, some screen readers
  // wouldn't announce the sentence.
  return (
    <p role="status" className="text-sm text-stone-600">
      {isSlow && (
        <span className="mt-3 block">
          The server is waking up. This can take about a minute.
        </span>
      )}
    </p>
  )
}
