import { useState } from 'react'
import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import { forgotPassword } from '../api.js'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)

    try {
      await forgotPassword(email)
      setSubmitted(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (submitted) {
    return (
      <>
        <Navbar />
        <div className="auth-shell">
          <div className="auth-card">
            <div className="auth-eyebrow">Check your inbox</div>
            <h1>Reset link sent</h1>
            <p className="auth-sub">
              If an account exists for {email}, we've sent a password reset link.
              Please check your email and follow the instructions.
            </p>
            <p className="help-text">
              The link will expire in 2 hours. If you don't see the email, check your spam folder.
            </p>
            <Link to="/login" className="btn btn-primary btn-block">
              Back to Login
            </Link>
          </div>
        </div>
      </>
    )
  }

  return (
    <>
      <Navbar />
      <div className="auth-shell">
        <div className="auth-card">
          <div className="auth-eyebrow">Forgot password</div>
          <h1>Reset your password</h1>
          <p className="auth-sub">
            Enter your email address and we'll send you a link to reset your password.
          </p>

          <form onSubmit={handleSubmit} noValidate>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                name="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
              />
            </div>

            {error && <div className="field-error" style={{ marginBottom: 16 }}>{error}</div>}

            <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
              {submitting ? 'Sending...' : 'Send Reset Link'}
            </button>
          </form>

          <div className="auth-foot">
            Remember your password? <Link to="/login">Log in</Link>
          </div>
        </div>
      </div>
    </>
  )
}