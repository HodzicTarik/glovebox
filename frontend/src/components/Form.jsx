import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { formatSentence } from '../format.js'
import Button from './Button.jsx'
import ConfirmDialog from './ConfirmDialog.jsx'
import Layout from './Layout.jsx'
import LicensePlate from './LicensePlate.jsx'
import PageState from './PageState.jsx'

// Their sentences say what the owner can do. A 422 can also have none.
const EXPLAINED_BY_API = [409, 413, 422]

function explain({ problem, status, sentence }) {
  if (problem) return problem
  if (EXPLAINED_BY_API.includes(status) && sentence) return formatSentence(sentence)
  if (status === 422) return "We can't save this. Please check the fields."
  return "We can't reach the server. Please try again."
}

// The form of every logged-in page. After saving, it goes back to the page
// before it, so the back button doesn't open the form again.
// - title: stands in the band at the top, and vehicle below it, so the owner sees which one it is about
// - backTo: where it leads if it was opened directly, without a page before it
// - findProblem: gets the FormData and returns a sentence if something is
//   missing that the fields can't check themselves. Nothing is sent then.
// - onSave: gets the FormData and returns the promise of the API call
// - onSaved: gets the answer of the API and replaces going back
// - onNotFound: runs when saving gives 404, if it is about more than a vehicle
// - deletion: adds a red button, as { label, question, explanation, onDelete,
//   onDeleted }
export default function Form({
  title,
  vehicle,
  backTo,
  findProblem,
  onSave,
  onSaved,
  onNotFound,
  deletion,
  children,
}) {
  const navigate = useNavigate()
  const location = useLocation()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState(null)
  const [isAsking, setIsAsking] = useState(false)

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
    const problem = findProblem?.(fields)
    if (problem) {
      setError({ problem })
      return
    }
    setIsSaving(true)
    setError(null)
    let answer
    try {
      answer = await onSave(fields)
    } catch (saveError) {
      if (saveError.status === 404 && onNotFound) onNotFound()
      else setError(saveError)
      setIsSaving(false)
      return
    }
    if (!isOpen.current) return
    if (onSaved) onSaved(answer)
    else leave()
  }

  // The vehicle was deleted in the meantime, so the form can't be saved.
  if (error?.status === 404) {
    return (
      <Layout>
        <PageState status="error" error={error} />
      </Layout>
    )
  }

  const band = (
    <>
      <h1 className="text-title font-bold">{title}</h1>
      {vehicle && (
        <div className="mt-2.5 flex flex-wrap items-center gap-2">
          <span className="text-label wrap-anywhere text-stone-600">
            {vehicle.make} {vehicle.model}
          </span>
          <LicensePlate>{vehicle.license_plate}</LicensePlate>
        </div>
      )}
    </>
  )

  return (
    <Layout title={band}>
      <form
        onSubmit={submit}
        className="mx-auto max-w-xl rounded-xl border border-line bg-white px-4 pt-0.5 pb-4 lg:px-6 lg:pt-2.5 lg:pb-6"
      >
        {children}

        {error && (
          <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
            {explain(error)}
          </p>
        )}

        <div className="mt-5.5 flex gap-2.5">
          <Button type="submit" disabled={isSaving}>
            {isSaving ? 'Saving…' : 'Save'}
          </Button>
          <Button look="second" onClick={leave} disabled={isSaving}>
            Cancel
          </Button>
        </div>

        {deletion && (
          <div className="mt-8">
            <Button
              look="delete"
              onClick={() => setIsAsking(true)}
              disabled={isSaving}
            >
              {deletion.label}
            </Button>
          </div>
        )}
      </form>

      {isAsking && (
        <ConfirmDialog
          question={deletion.question}
          explanation={deletion.explanation}
          onDelete={deletion.onDelete}
          onDeleted={deletion.onDeleted ?? leave}
          onClose={() => setIsAsking(false)}
        />
      )}
    </Layout>
  )
}
