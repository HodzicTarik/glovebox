const STATUSES = {
  overdue: { word: 'Overdue', color: 'text-red-700' },
  due_soon: { word: 'Due soon', color: 'text-orange-700' },
  ok: { word: 'OK', color: 'text-green-700' },
  unknown: { word: 'Unknown', color: 'text-stone-600' },
  none: { word: 'No interval', color: 'text-stone-600' },
}

// - status: the status of an item as it is in the API
export default function StatusLabel({ status }) {
  const { word, color } = STATUSES[status]

  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 text-sm/5.25 font-semibold ${color}`}
    >
      <span className="size-2 rounded-full bg-current" />
      {word}
    </span>
  )
}

// A thin bar that shows how much of an interval is used. The lines above it say
// the same, so screen readers skip it.
// - share: from 0 to 1
export function StatusBar({ status, share }) {
  return (
    <div
      aria-hidden="true"
      className="mt-1.75 mb-0.5 h-1 overflow-hidden rounded-full bg-sand"
    >
      <div
        className={`h-full rounded-full bg-current ${STATUSES[status].color}`}
        style={{ width: `${share * 100}%` }}
      />
    </div>
  )
}
