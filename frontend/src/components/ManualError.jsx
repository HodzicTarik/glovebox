// Why the pages can't be prepared or a question can't be answered right now.
// - error: the ApiError. A 503 has a sentence that says what is wrong.
export default function ManualError({ error }) {
  return (
    <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
      {error.status === 503 && error.sentence
        ? error.sentence
        : "We can't reach the server. Please try again."}
    </p>
  )
}
