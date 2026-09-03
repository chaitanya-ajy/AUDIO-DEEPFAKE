import { useState, useEffect } from 'react'
import { useSearchParams, useNavigate, Link } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import { verifyEmail } from '../api.js'

export default function VerifyEmail() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [token, setToken] = useState('')
  const [loading, setLoading] = useState(true)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    const tokenParam = searchParams.get('token')
    if (tokenParam) {
      setToken(tokenParam)
      verifyToken(tokenParam)
    } else {
      setError('Invalid or missing verification token')
      setLoading(false)
    }
  }, [searchParams])

  async function verifyToken(tokenParam) {
    try {
      await verifyEmail(tokenParam)
      setSuccess(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="auth-shell">
          <div className="auth-card">
            <div className="loading-state">
              <div className="spinner" />
              <p>Verifying your email...</p>
            </div>
          </div>
        </div>
      </>
    )
  }

  if (success) {
    return (
      <>
        <Navbar />
        <div className="auth-shell">
          <div className="auth-card">
            <div className="auth-eyebrow">Verified!</div>
            <h1>Email verified</h1>
            <p className="auth-sub">
              Your email has been successfully verified. You now have full access to all features.
            </p>
            <Link to="/detect" className="btn btn-primary btn-block">
              Start Analyzing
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
          <div className="auth-eyebrow">Verification failed</div>
          <h1>Could not verify email</h1>
          <p className="auth-sub">
            {error || 'The verification link may have expired or already been used.'}
          </p>
          <p style={{ marginBottom: 24, fontSize: 14 }}>
            Please try logging in, or request a new verification email from your account settings.
          </p>
          <Link to="/login" className="btn btn-primary btn-block">
            Go to Login
          </Link>
        </div>
      </div>
    </>
  )
}