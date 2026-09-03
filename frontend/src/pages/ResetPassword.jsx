import { useState, useEffect } from 'react'
import { useSearchParams, useNavigate, Link } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import { resetPassword } from '../api.js'

export default function ResetPassword() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [token, setToken] = useState('')
  const [passwords, setPasswords] = useState({
    new: '',
    confirm: ''
  })
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    const tokenParam = searchParams.get('token')
    if (tokenParam) {
      setToken(tokenParam)
    } else {
      setError('Invalid or missing reset token')
    }
  }, [searchParams])

  function validate() {
    if (!passwords.new) return 'Please enter a new password'
    if (passwords.new.length < 8) return 'Password must be at least 8 characters'
    if (passwords.new !== passwords.confirm) return 'Passwords do not match'
    return null
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)

    const validationError = validate()
    if (validationError) {
      setError(validationError)
      return
    }

    setSubmitting(true)
    try {
      await resetPassword(token, passwords.new)
      setSuccess(true)
      setTimeout(() => navigate('/login'), 3000)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (success) {
    return (
      <>
        <Navbar />
        <div className="auth-shell">
          <div className="auth-card">
            <div className="auth-eyebrow">Success</div>
            <h1>Password reset successful</h1>
            <p className="auth-sub">
              Your password has been updated. You can now log in with your new password.
            </p>
            <Link to="/login" className="btn btn-primary btn-block">
              Go to Login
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
          <div className="auth-eyebrow">New password</div>
          <h1>Reset your password</h1>
          <p className="auth-sub">
            Enter a new password for your account.
          </p>

          <form onSubmit={handleSubmit} noValidate>
            <div className="field">
              <label htmlFor="new">New password</label>
              <input
                id="new"
                name="new"
                type="password"
                placeholder="At least 8 characters"
                value={passwords.new}
                onChange={e => setPasswords({ ...passwords, new: e.target.value })}
              />
            </div>

            <div className="field">
              <label htmlFor="confirm">Confirm new password</label>
              <input
                id="confirm"
                name="confirm"
                type="password"
                placeholder="Re-enter your new password"
                value={passwords.confirm}
                onChange={e => setPasswords({ ...passwords, confirm: e.target.value })}
              />
            </div>

            {error && <div className="field-error" style={{ marginBottom: 16 }}>{error}</div>}

            <button
              type="submit"
              className="btn btn-primary btn-block"
              disabled={submitting || !token}
            >
              {submitting ? 'Resetting...' : 'Reset Password'}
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