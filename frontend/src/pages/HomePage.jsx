import Button from '../components/Button.jsx'
import { useSession } from '../stores/session.js'

// Temporary. Phase 5 replaces it with the real pages.
export default function HomePage() {
  const user = useSession((session) => session.user)
  const logOut = useSession((session) => session.logOut)

  return (
    <>
      <p className="font-medium break-words">{user.email}</p>
      <p className="mt-1 mb-5 text-slate-600">Your vehicles will appear here.</p>
      <Button onClick={logOut}>Log out</Button>
    </>
  )
}
