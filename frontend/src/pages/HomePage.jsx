import { useSession } from '../stores/session.js'

// Temporary. Phase 5 replaces it with the real pages.
export default function HomePage() {
  const user = useSession((session) => session.user)
  const logOut = useSession((session) => session.logOut)

  return (
    <>
      <p className="break-words">{user.email}</p>
      <p className="mt-4 text-slate-600">Your vehicles will appear here.</p>
      <button
        type="button"
        onClick={logOut}
        className="mt-5 min-h-11 w-full cursor-pointer rounded-lg bg-slate-900 px-4 font-medium text-white hover:bg-slate-700"
      >
        Log out
      </button>
    </>
  )
}
