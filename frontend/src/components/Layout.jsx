import { Link } from 'react-router'
import { useSession } from '../stores/session.js'
import Button from './Button.jsx'

// The white band at the top of every page.
export function Band({ children }) {
  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto max-w-7xl px-4 pt-3.5 pb-6 lg:px-6">{children}</div>
    </header>
  )
}

// The band and the space for the content of every logged-in page.
// - title: what stands in the band below "Glovebox"
export default function Layout({ title, children }) {
  const logOut = useSession((session) => session.logOut)

  return (
    <>
      <Band>
        <div className="flex items-center justify-between">
          {/* This looks like a logo, so it doesn't have the look of a link. */}
          <Link to="/" className="tap-area text-logo font-bold text-espresso">
            Glovebox
          </Link>
          <Button look="link" onClick={logOut} className="text-label">
            Log out
          </Button>
        </div>
        {title && <div className="mt-4">{title}</div>}
      </Band>
      <main className="mx-auto max-w-7xl px-4 pt-6 pb-8 lg:px-6 lg:pt-7">
        {children}
      </main>
    </>
  )
}
