import { useEffect, useState } from 'react'

const LOADING = { status: 'loading' }

// Loads the data of a page when it opens. load is a function that gets the id of
// the vehicle, if the page has one, and returns a promise. It has to stay the
// same between renders, or it loads again.
// - status: loading, error or loaded
// - data: only if status is loaded
// - error: only if status is error
// - reload: loads again. Data that is already there stays until the new data
//   arrives.
export function useLoad(load, vehicleId) {
  const [saved, setState] = useState(LOADING)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    // An answer that comes after the page was left or loaded again is ignored.
    let isCurrent = true
    load(vehicleId).then(
      (data) => isCurrent && setState({ vehicleId, status: 'loaded', data }),
      (error) => isCurrent && setState({ vehicleId, status: 'error', error }),
    )
    return () => {
      isCurrent = false
    }
  }, [load, vehicleId, attempt])

  // The browser can go from one vehicle straight to another. The old one must
  // not be shown at the new address.
  const state = saved.vehicleId === vehicleId ? saved : LOADING

  function reload() {
    if (state.status === 'error') setState(LOADING)
    setAttempt(attempt + 1)
  }

  return { ...state, reload }
}
