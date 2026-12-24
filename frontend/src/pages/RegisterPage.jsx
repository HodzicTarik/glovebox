import { Link } from 'react-router'
import AuthForm from '../components/AuthForm.jsx'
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
      <Link
        to="/login"
        className="inline-block py-2 text-caramel underline hover:text-espresso"
      >
        Log in
      </Link>
    </AuthForm>
  )
}
