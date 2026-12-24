import { useEffect, useState } from 'react'

const LOADING = { status: 'loading' }

// Loads the data of a page when it opens. load is a function that returns a
// promise. It has to stay the same between renders, or it loads again.
// - status: loading, error or loaded
// - data: only if status is loaded
// - error: only if status is error
// - reload: loads again. Data that is already there stays until the new data
//   arrives.
export function useLoad(load) {
  const [state, setState] = useState(LOADING)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    // An answer that comes after the page was left or loaded again is ignored.
    let isCurrent = true
    load().then(
      (data) => isCurrent && setState({ status: 'loaded', data }),
      (error) => isCurrent && setState({ status: 'error', error }),
    )
    return () => {
      isCurrent = false
    }
  }, [load, attempt])

  function reload() {
    if (state.status === 'error') setState(LOADING)
    setAttempt(attempt + 1)
  }

  return { ...state, reload }
}
