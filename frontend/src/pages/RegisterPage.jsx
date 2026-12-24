import AuthForm from '../components/AuthForm.jsx'
import Button from '../components/Button.jsx'
import { useSession } from '../stores/session.js'

const ERRORS = {
  409: 'This email is already registered.',
  422: 'Enter a valid email address and a password with 8 to 128 characters.',
}

export default function RegisterPage() {
  const register = useSession((session) => session.register)

  return (
    <AuthForm
      title="Create an account"
      sendingText="Creating your account…"
      isNewPassword
      errors={ERRORS}
      onSubmit={register}
    >
      Already have an account?{' '}
      <Button look="linkInSentence" to="/login">
        Log in
      </Button>
    </AuthForm>
  )
}
