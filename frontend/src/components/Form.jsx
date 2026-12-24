import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { formatSentence } from '../format.js'
import Button from './Button.jsx'

function explain({ status, sentence }) {
  if (status === 409 && sentence) return formatSentence(sentence)
  if (status === 422) return "We can't save this. Please check the fields."
  return "We can't reach the server. Please try again."
}

// The form of every logged-in page. After saving, it goes back to the page
// before it, so the back button doesn't open the form again.
// - backTo: where it leads if it was opened directly, without a page before it
// - onSave: gets the FormData and returns the promise of the API call
export default function Form({ title, backTo, onSave, children }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState(null)

  // The user can leave with the back button while the form is being sent. It
  // must not go back a second time then.
  const isOpen = useRef(false)
  useEffect(() => {
    isOpen.current = true
    return () => {
      isOpen.current = false
    }
  }, [])

  function leave() {
    // The first page of a visit has this key.
    if (location.key === 'default') navigate(backTo, { replace: true })
    else navigate(-1)
  }

  async function submit(event) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    setIsSaving(true)
    setError(null)
    try {
      await onSave(fields)
    } catch (saveError) {
      setError(explain(saveError))
      setIsSaving(false)
      return
    }
    if (isOpen.current) leave()
  }

  return (
    <form
      onSubmit={submit}
      className="mx-auto max-w-xl rounded-xl border border-stone-200 bg-white p-5"
    >
      <h1 className="text-2xl font-semibold">{title}</h1>
      {children}

      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
          {error}
        </p>
      )}

      <div className="mt-5 grid grid-cols-2 gap-3">
        <Button type="submit" disabled={isSaving}>
          {isSaving ? 'Saving…' : 'Save'}
        </Button>
        <Button look="second" onClick={leave} disabled={isSaving}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
