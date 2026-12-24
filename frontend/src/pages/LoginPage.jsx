import { Link } from 'react-router'
import AuthForm from '../components/AuthForm.jsx'
import { useSession } from '../stores/session.js'

const ERRORS = {
  401: 'Wrong email or password.',
  422: 'Check your email and password.',
}

export default function LoginPage() {
  const logIn = useSession((session) => session.logIn)

  return (
    <AuthForm
      title="Log in"
      sendingText="Logging in…"
      errors={ERRORS}
      onSubmit={logIn}
    >
      No account yet?{' '}
      <Link
        to="/register"
        className="inline-block py-2 text-caramel underline hover:text-espresso"
      >
        Create an account
      </Link>
    </AuthForm>
  )
}
