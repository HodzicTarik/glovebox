const API_URL = `${import.meta.env.VITE_API_URL}/api`
// The free server sleeps after 15 minutes and needs about a minute to wake up.
const TIMEOUT_MS = 2 * 60_000
// The API reads the whole PDF before it answers.
const UPLOAD_TIMEOUT_MS = 5 * 60_000
// The API itself gives up after at most 128 seconds.
const QUESTION_TIMEOUT_MS = 140_000

// The name under which the browser keeps the login token in localStorage.
export const TOKEN_KEY = 'glovebox-token'

// - status: the status code of the response, or null if there was no answer
// - sentence: the explanation of the API, or null if there is none
export class ApiError extends Error {
  constructor(status, sentence = null) {
    super(status ? `The API answered with ${status}` : "The API didn't answer")
    this.name = 'ApiError'
    this.status = status
    this.sentence = sentence
  }
}

// The session sets this function, because it can't be imported here: it already
// imports this file.
let handleRefusedLogin = () => {}
export const onRefusedLogin = (handler) => {
  handleRefusedLogin = handler
}

// A 422 has a list of errors instead of a sentence.
async function readSentence(response) {
  try {
    const { detail } = await response.json()
    return typeof detail === 'string' ? detail : null
  } catch {
    return null
  }
}

// Returns the JSON of the response, or null if it has no content. Throws an
// ApiError for everything that isn't a success.
// - body: an object that is sent as JSON, or a FormData with a file
// - needsLogin: the call sends the token, and a 401 logs the user out
async function request(
  method,
  path,
  body,
  { needsLogin = true, timeoutMs = TIMEOUT_MS } = {},
) {
  const headers = {}
  // Read again for every call, because another tab may have logged out.
  const token = needsLogin && localStorage.getItem(TOKEN_KEY)
  if (token) headers.Authorization = `Bearer ${token}`
  // The browser sets the type of a FormData itself.
  const isJson = body && !(body instanceof FormData)
  if (isJson) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: isJson ? JSON.stringify(body) : body,
      signal: AbortSignal.timeout(timeoutMs),
    })
  } catch {
    throw new ApiError(null)
  }
  if (!response.ok) {
    if (response.status === 401 && needsLogin) handleRefusedLogin()
    throw new ApiError(response.status, await readSentence(response))
  }
  return response.status === 204 ? null : response.json()
}

// Both return { access_token }. A wrong password also gives 401, but it must not
// log out another tab.
export const register = (email, password) =>
  request('POST', '/auth/register', { email, password }, { needsLogin: false })

export const logIn = (email, password) =>
  request('POST', '/auth/login', { email, password }, { needsLogin: false })

// Returns { email }.
export const getMe = () => request('GET', '/auth/me')

export const getVehicles = () => request('GET', '/vehicles')

export const getVehicle = (vehicleId) => request('GET', `/vehicles/${vehicleId}`)

export const createVehicle = (vehicle) => request('POST', '/vehicles', vehicle)

export const changeVehicle = (vehicleId, vehicle) =>
  request('PUT', `/vehicles/${vehicleId}`, vehicle)

export const deleteVehicle = (vehicleId) =>
  request('DELETE', `/vehicles/${vehicleId}`)

// The items in the order they were added, each with its calculated status.
export const getItems = (vehicleId) =>
  request('GET', `/vehicles/${vehicleId}/items`)

// A deleted item with the same name and kind comes back instead.
export const createItem = (vehicleId, item) =>
  request('POST', `/vehicles/${vehicleId}/items`, item)

export const changeItem = (vehicleId, itemId, item) =>
  request('PUT', `/vehicles/${vehicleId}/items/${itemId}`, item)

export const deleteItem = (vehicleId, itemId) =>
  request('DELETE', `/vehicles/${vehicleId}/items/${itemId}`)

// The services come with the newest first, each with its items.
export const getServices = (vehicleId) =>
  request('GET', `/vehicles/${vehicleId}/services`)

export const createService = (vehicleId, service) =>
  request('POST', `/vehicles/${vehicleId}/services`, service)

export const changeService = (vehicleId, serviceId, service) =>
  request('PUT', `/vehicles/${vehicleId}/services/${serviceId}`, service)

export const deleteService = (vehicleId, serviceId) =>
  request('DELETE', `/vehicles/${vehicleId}/services/${serviceId}`)

// The entries come with the newest first and don't contain the services.
export const getMileageEntries = (vehicleId) =>
  request('GET', `/vehicles/${vehicleId}/mileage`)

// Replaces the entry of the same date, if there is one.
export const enterMileage = (vehicleId, entry) =>
  request('POST', `/vehicles/${vehicleId}/mileage`, entry)

export const deleteMileageEntry = (vehicleId, entryId) =>
  request('DELETE', `/vehicles/${vehicleId}/mileage/${entryId}`)

// Returns null if the vehicle has no manual.
export const getManual = (vehicleId) =>
  request('GET', `/vehicles/${vehicleId}/manual`)

// Replaces the old manual, if there is one.
// - form: a FormData with file and language
export const uploadManual = (vehicleId, form) =>
  request('PUT', `/vehicles/${vehicleId}/manual`, form, {
    timeoutMs: UPLOAD_TIMEOUT_MS,
  })

export const deleteManual = (vehicleId) =>
  request('DELETE', `/vehicles/${vehicleId}/manual`)

// Continues with the pages that aren't ready, and returns the manual.
export const prepareManual = (vehicleId) =>
  request('POST', `/vehicles/${vehicleId}/manual/prepare`)

// Returns { answer, excerpts }. answer is null if the manual has none.
export const askQuestion = (vehicleId, question) =>
  request('POST', `/vehicles/${vehicleId}/manual/questions`, { question }, {
    timeoutMs: QUESTION_TIMEOUT_MS,
  })
