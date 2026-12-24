import { Link } from 'react-router'
import Button from './Button.jsx'

// what: for example "vehicle"
export function NotFound({ what, to, children }) {
  return (
    <div role="alert">
      <h2 className="text-lg font-medium">This {what} doesn't exist.</h2>
      <Link
        to={to}
        className="inline-block py-2 text-caramel underline hover:text-espresso"
      >
        {children}
      </Link>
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
    <div role="alert" className="max-w-sm">
      <h2 className="text-lg font-medium">We can't reach the server.</h2>
      <p className="mt-1 mb-5 text-stone-600">Please try again.</p>
      <Button onClick={onRetry} className="w-full">
        Try again
      </Button>
    </div>
  )
}
