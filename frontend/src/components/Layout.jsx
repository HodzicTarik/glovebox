import { Link } from 'react-router'
import { useSession } from '../stores/session.js'
import Button from './Button.jsx'

// The header and the space for the content of every logged-in page.
export default function Layout({ children }) {
  const logOut = useSession((session) => session.logOut)

  return (
    <>
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-2">
          {/* This looks like a logo, so it doesn't have the look of a link. */}
          <Link to="/" className="py-2 text-lg font-bold text-espresso">
            Glovebox
          </Link>
          <Button look="second" onClick={logOut}>
            Log out
          </Button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">{children}</main>
    </>
  )
}
