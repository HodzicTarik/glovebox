import { useState } from 'react'
import { Link } from 'react-router'
import { useSession } from '../stores/session.js'

export default function RegisterPage() {
  const register = useSession((session) => session.register)
  const [failed, setFailed] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setFailed(false)
    const form = new FormData(event.currentTarget)
    try {
      await register(form.get('email'), form.get('password'))
    } catch {
      setFailed(true)
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <h2 className="text-lg font-medium">Create an account</h2>
      <label>
        Email
        <input
          name="email"
          type="email"
          required
          className="mt-1 min-h-11 w-full rounded-lg border border-slate-300 px-3"
        />
      </label>
      <label>
        Password, at least 8 characters
        <input
          name="password"
          type="password"
          required
          minLength={8}
          className="mt-1 min-h-11 w-full rounded-lg border border-slate-300 px-3"
        />
      </label>
      {failed && <p role="alert">That didn't work. Please try again.</p>}
      <button
        type="submit"
        className="min-h-11 cursor-pointer rounded-lg bg-slate-900 px-4 font-medium text-white hover:bg-slate-700"
      >
        Create an account
      </button>
      <Link to="/login" className="underline">
        Log in
      </Link>
    </form>
  )
}
