import { useId, useState } from 'react'
import Button from './Button.jsx'
import { FIELD_STYLE, LABEL_STYLE } from './Field.jsx'
import WakingUp from './WakingUp.jsx'

// The form that login and registration share.
// - isNewPassword: the user chooses a password instead of entering an old one
// - errors: the message for each status code that has its own explanation
// - children: the link to the other page
export default function AuthForm({
  title,
  sendingText,
  isNewPassword = false,
  errors,
  onSubmit,
  children,
}) {
  const id = useId()
  const [isSending, setIsSending] = useState(false)
  const [isPasswordShown, setIsPasswordShown] = useState(false)
  const [error, setError] = useState(null)

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setIsSending(true)
    setError(null)
    try {
      // After a success, the app shows another page instead of this form.
      await onSubmit(form.get('email'), form.get('password'))
    } catch ({ status }) {
      setError(errors[status] ?? "We can't reach the server. Please try again.")
      setIsSending(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <h2 className="text-heading font-bold">{title}</h2>

      <label htmlFor={`${id}-email`} className={LABEL_STYLE}>
        Email
      </label>
      {/* Password managers save the email as the username. */}
      <input
        id={`${id}-email`}
        name="email"
        type="email"
        autoComplete="username"
        required
        className={FIELD_STYLE}
      />

      <label htmlFor={`${id}-password`} className={LABEL_STYLE}>
        Password
      </label>
      <div className="relative">
        <input
          id={`${id}-password`}
          name="password"
          type={isPasswordShown ? 'text' : 'password'}
          autoComplete={isNewPassword ? 'new-password' : 'current-password'}
          autoCapitalize="none"
          spellCheck={false}
          required
          minLength={isNewPassword ? 8 : undefined}
          aria-describedby={isNewPassword ? `${id}-hint` : undefined}
          className={`${FIELD_STYLE} pr-18`}
        />
        {/* It is as high as the field, so it needs no bigger area to tap. */}
        <Button
          look="linkInSentence"
          onClick={() => setIsPasswordShown(!isPasswordShown)}
          aria-label={isPasswordShown ? 'Hide password' : 'Show password'}
          className="absolute inset-y-0 right-0 w-16 rounded-lg text-sm"
        >
          {isPasswordShown ? 'Hide' : 'Show'}
        </Button>
      </div>
      {isNewPassword && (
        <p id={`${id}-hint`} className="mt-1.25 text-sm text-stone-600">
          At least 8 characters
        </p>
      )}

      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-800">
          {error}
        </p>
      )}

      <div className="mt-5">
        <Button type="submit" disabled={isSending}>
          {isSending ? sendingText : title}
        </Button>
      </div>
      {isSending && <WakingUp />}
      <p className="mt-3 text-stone-600">{children}</p>
    </form>
  )
}
