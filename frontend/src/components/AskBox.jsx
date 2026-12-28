import { useState } from 'react'
import { askQuestion } from '../services/api.js'
import Button from './Button.jsx'
import Field, { FIELD_STYLE } from './Field.jsx'
import ManualError from './ManualError.jsx'

// - result: { answer, excerpts }. answer is null if the manual has none.
function Answer({ result: { answer, excerpts } }) {
  if (answer === null) {
    return <p className="mt-4">We found no answer in the text of the manual.</p>
  }

  return (
    <>
      <p className="mt-4 whitespace-pre-line wrap-anywhere">{answer}</p>
      <ul>
        {excerpts.map(({ page_number, excerpt }, index) => (
          <li key={index} className="mt-4 text-sm/5.25">
            <h4 className="font-semibold">Page {page_number} of the PDF</h4>
            <blockquote className="mt-1 border-l-2 border-line pl-3 wrap-anywhere text-stone-600">
              {excerpt}
            </blockquote>
          </li>
        ))}
      </ul>
    </>
  )
}

// Answers questions from the manual of a vehicle. Nothing is saved, so the
// question and the answer are gone after leaving the page.
// - onManualMissing: runs if the manual was deleted in the meantime
export default function AskBox({ vehicleId, onManualMissing }) {
  const [isAsking, setIsAsking] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  async function ask(event) {
    event.preventDefault()
    const form = event.currentTarget
    const field = form.elements.question
    // The browser accepts a question that has only spaces, but the API doesn't.
    field.value = field.value.trim()
    if (!form.reportValidity()) return

    setIsAsking(true)
    // The old answer must not stand below a new question.
    setResult(null)
    setError(null)
    try {
      setResult(await askQuestion(vehicleId, field.value))
    } catch (askError) {
      if (askError.status === 404) onManualMissing()
      else setError(askError)
    }
    setIsAsking(false)
  }

  // Enter sends the question, and Shift+Enter starts a new line.
  function sendWithEnter(event) {
    // Some keyboards also use Enter to finish a word.
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) {
      return
    }
    event.preventDefault()
    // The disabled button doesn't stop this way of sending.
    if (!isAsking) event.currentTarget.form.requestSubmit()
  }

  return (
    <>
      <form onSubmit={ask}>
        <Field
          as="textarea"
          label="Ask a question about the manual"
          hint="Answers are written by AI from the text of the manual. It can't see pictures or symbols. Check the page, and compare a warning light with its picture."
          name="question"
          placeholder="For example: How do I jump-start the car?"
          onKeyDown={sendWithEnter}
          rows={3}
          maxLength={500}
          className={`${FIELD_STYLE} block py-2 placeholder:text-stone-600`}
          required
        />
        <Button type="submit" disabled={isAsking} className="mt-4">
          {isAsking ? 'Asking…' : 'Ask'}
        </Button>
      </form>
      {error && <ManualError error={error} />}
      {/* It is always on the page, so screen readers notice a new answer. */}
      <div role="status">{result && <Answer result={result} />}</div>
    </>
  )
}
