import { useSession } from '../stores/session.js'

// Temporary. Phase 5 replaces it with the real pages.
export default function HomePage() {
  const user = useSession((session) => session.user)

  return (
    <>
      <p className="font-medium break-words">{user.email}</p>
      <p className="mt-1 text-stone-600">Your vehicles will appear here.</p>
    </>
  )
}
