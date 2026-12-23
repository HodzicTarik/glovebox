const API_URL = `${import.meta.env.VITE_API_URL}/api`
const TIMEOUT_MS = 10_000

// The name under which the browser keeps the login token in localStorage.
export const TOKEN_KEY = 'glovebox-token'

// status is the status code of the response, or null if there was no answer.
export class ApiError extends Error {
  constructor(status) {
    super(status ? `The API answered with ${status}` : "The API didn't answer")
    this.name = 'ApiError'
    this.status = status
  }
}

// Sends the token if there is one. Returns the JSON of the response and throws
// an ApiError for everything that isn't a success.
async function request(method, path, body) {
  const headers = {}
  // Read again for every call, because another tab may have logged out.
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) headers.Authorization = `Bearer ${token}`
  if (body) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    throw new ApiError(null)
  }
  if (!response.ok) throw new ApiError(response.status)
  return response.json()
}

// Both return { access_token }.
export const register = (email, password) =>
  request('POST', '/auth/register', { email, password })

export const logIn = (email, password) =>
  request('POST', '/auth/login', { email, password })

// Returns { email }.
export const getMe = () => request('GET', '/auth/me')
