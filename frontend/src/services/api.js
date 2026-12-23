const API_URL = `${import.meta.env.VITE_API_URL}/api`
const TIMEOUT_MS = 10_000

// Returns { status, database }. A 503 is a normal answer here: the API works,
// but the database doesn't. Throws if the API can't be reached.
export async function getHealth() {
  const response = await fetch(`${API_URL}/health`, {
    signal: AbortSignal.timeout(TIMEOUT_MS),
  })
  if (!response.ok && response.status !== 503) {
    throw new Error(`The health check failed with status ${response.status}`)
  }
  return response.json()
}
