import { useEffect, useId, useRef, useState } from 'react'
import Button from './Button.jsx'

// Asks before something is deleted. The window is open as long as this
// component is on the page.
// - onDelete: returns the promise of the API call
// - onDeleted: runs after it was deleted
// - onClose: runs when the user cancels
export default function ConfirmDialog({
  question,
  explanation,
  onDelete,
  onDeleted,
  onClose,
}) {
  const id = useId()
  const dialog = useRef(null)
  const cancelButton = useRef(null)
  const [isDeleting, setIsDeleting] = useState(false)
  const [hasFailed, setHasFailed] = useState(false)

  useEffect(() => {
    dialog.current.showModal()
    // Otherwise the focus is on the red button, and Enter would delete.
    cancelButton.current.focus()
  }, [])

  async function confirm() {
    setIsDeleting(true)
    setHasFailed(false)
    try {
      await onDelete()
    } catch (error) {
      // 404 means that it is already deleted.
      if (error.status !== 404) {
        setHasFailed(true)
        setIsDeleting(false)
        return
      }
    }
    // It is empty if the user has left the page in the meantime.
    if (dialog.current) onDeleted()
  }

  return (
    // The Escape key doesn't close the window while the app deletes. Browsers
    // that don't know closedby yet use onCancel.
    <dialog
      ref={dialog}
      aria-labelledby={`${id}-question`}
      aria-describedby={`${id}-explanation`}
      closedby={isDeleting ? 'none' : 'closerequest'}
      onCancel={(event) => isDeleting && event.preventDefault()}
      onClose={onClose}
      className="m-auto w-[calc(100%-2rem)] max-w-sm rounded-xl border border-line bg-white p-5 text-stone-900 backdrop:bg-stone-900/40"
    >
      <h2 id={`${id}-question`} className="text-heading font-bold wrap-anywhere">
        {question}
      </h2>
      <p id={`${id}-explanation`} className="mt-1 wrap-anywhere text-stone-600">
        {explanation}
      </p>

      {hasFailed && (
        <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
          We can't reach the server. Please try again.
        </p>
      )}

      <div className="mt-5 flex gap-2.5">
        <Button look="confirm" onClick={confirm} disabled={isDeleting}>
          {isDeleting ? 'Deleting…' : 'Delete'}
        </Button>
        <Button
          ref={cancelButton}
          look="second"
          onClick={() => dialog.current.close()}
          disabled={isDeleting}
        >
          Cancel
        </Button>
      </div>
    </dialog>
  )
}
