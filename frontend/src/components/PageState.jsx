import Button from './Button.jsx'

// what: for example "vehicle"
export function NotFound({ what, to, children }) {
  return (
    <div role="alert">
      <h2 className="mb-1 text-heading font-semibold">This {what} doesn't exist.</h2>
      <Button look="link" to={to} className="wrap-anywhere">
        {children}
      </Button>
    </div>
  )
}

// What a page shows as long as it has no data.
// - status: loading or error
// - error: the ApiError, if there is one
// - onRetry: runs when the user tries again
export default function PageState({ status, error, onRetry }) {
  if (status === 'loading') {
    return (
      <p role="status" className="text-stone-600">
        Loading…
      </p>
    )
  }

  // 422 means that the id in the address isn't valid.
  if (error?.status === 404 || error?.status === 422) {
    return (
      <NotFound what="vehicle" to="/">
        My vehicles
      </NotFound>
    )
  }

  return (
    <div role="alert">
      <h2 className="text-heading font-semibold">We can't reach the server.</h2>
      <p className="mt-1 mb-5 text-stone-600">Please try again.</p>
      <Button onClick={onRetry}>Try again</Button>
    </div>
  )
}
