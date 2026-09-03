import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import {
  getProfile,
  updateProfile,
  changePassword,
  deleteAccount,
  resendVerificationEmail,
  isLoggedIn
} from '../api.js'

export default function Settings() {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('profile')
  const [profile, setProfile] = useState(null)
  const [form, setForm] = useState({ name: '', email: '' })
  const [passwords, setPasswords] = useState({
    current: '',
    new: '',
    confirm: ''
  })
  const [deleteForm, setDeleteForm] = useState({ password: '' })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)

  useEffect(() => {
    if (!isLoggedIn()) {
      navigate('/login')
      return
    }
    loadProfile()
  }, [])

  async function loadProfile() {
    setLoading(true)
    try {
      const data = await getProfile()
      setProfile(data)
      setForm({ name: data.name, email: data.email })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function clearMessages() {
    setError(null)
    setSuccess(null)
  }

  async function handleProfileUpdate(e) {
    e.preventDefault()
    clearMessages()
    setSaving(true)
    try {
      const data = await updateProfile(form)
      setProfile(data)
      setSuccess('Profile updated successfully!')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handlePasswordChange(e) {
    e.preventDefault()
    clearMessages()

    if (passwords.new !== passwords.confirm) {
      setError('New passwords do not match')
      return
    }

    if (passwords.new.length < 8) {
      setError('New password must be at least 8 characters')
      return
    }

    setSaving(true)
    try {
      await changePassword({
        current_password: passwords.current,
        new_password: passwords.new
      })
      setPasswords({ current: '', new: '', confirm: '' })
      setSuccess('Password changed successfully!')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleAccountDelete(e) {
    e.preventDefault()
    if (!confirm('Are you sure? This action cannot be undone.')) return

    clearMessages()
    setSaving(true)
    try {
      await deleteAccount(deleteForm.password)
      localStorage.removeItem('token')
      navigate('/')
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  async function handleResendVerification() {
    clearMessages()
    try {
      await resendVerificationEmail(profile.email)
      setSuccess('Verification email sent!')
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="settings-shell">
          <div className="container">
            <div className="loading-state">
              <div className="spinner" />
              <p>Loading settings...</p>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  return (
    <>
      <Navbar />

      <div className="settings-shell">
        <div className="container">
          <div className="settings-header">
            <div className="section-label">Account</div>
            <h1>Settings</h1>
          </div>

          <div className="settings-layout">
            <div className="settings-tabs">
              <button
                className={`tab-btn ${activeTab === 'profile' ? 'active' : ''}`}
                onClick={() => setActiveTab('profile')}
              >
                Profile
              </button>
              <button
                className={`tab-btn ${activeTab === 'security' ? 'active' : ''}`}
                onClick={() => setActiveTab('security')}
              >
                Security
              </button>
              <button
                className={`tab-btn ${activeTab === 'verification' ? 'active' : ''}`}
                onClick={() => setActiveTab('verification')}
              >
                Verification
              </button>
              <button
                className={`tab-btn danger ${activeTab === 'danger' ? 'active' : ''}`}
                onClick={() => setActiveTab('danger')}
              >
                Danger Zone
              </button>
            </div>

            <div className="settings-content">
              {error && <div className="alert error">{error}</div>}
              {success && <div className="alert success">{success}</div>}

              {activeTab === 'profile' && (
                <form onSubmit={handleProfileUpdate} className="settings-form">
                  <h3>Profile Information</h3>
                  <div className="form-group">
                    <label>Name</label>
                    <input
                      type="text"
                      value={form.name}
                      onChange={e => setForm({ ...form, name: e.target.value })}
                    />
                  </div>
                  <div className="form-group">
                    <label>Email</label>
                    <input
                      type="email"
                      value={form.email}
                      onChange={e => setForm({ ...form, email: e.target.value })}
                    />
                    <p className="help-text">
                      Changing your email will require re-verification.
                    </p>
                  </div>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={saving}
                  >
                    {saving ? 'Saving...' : 'Save Changes'}
                  </button>
                </form>
              )}

              {activeTab === 'security' && (
                <form onSubmit={handlePasswordChange} className="settings-form">
                  <h3>Change Password</h3>
                  <div className="form-group">
                    <label>Current Password</label>
                    <input
                      type="password"
                      value={passwords.current}
                      onChange={e => setPasswords({ ...passwords, current: e.target.value })}
                    />
                  </div>
                  <div className="form-group">
                    <label>New Password</label>
                    <input
                      type="password"
                      value={passwords.new}
                      onChange={e => setPasswords({ ...passwords, new: e.target.value })}
                      placeholder="At least 8 characters"
                    />
                  </div>
                  <div className="form-group">
                    <label>Confirm New Password</label>
                    <input
                      type="password"
                      value={passwords.confirm}
                      onChange={e => setPasswords({ ...passwords, confirm: e.target.value })}
                    />
                  </div>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={saving || !passwords.current || !passwords.new}
                  >
                    {saving ? 'Changing...' : 'Change Password'}
                  </button>
                </form>
              )}

              {activeTab === 'verification' && (
                <div className="settings-form">
                  <h3>Email Verification</h3>
                  <div className="verification-status">
                    <div className="status-icon">
                      {profile?.email_verified ? (
                        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4fe3c1" strokeWidth="2">
                          <circle cx="12" cy="12" r="10" />
                          <polyline points="9 12 11 14 15 10" />
                        </svg>
                      ) : (
                        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#ffb86b" strokeWidth="2">
                          <circle cx="12" cy="12" r="10" />
                          <line x1="12" y1="8" x2="12" y2="12" />
                          <line x1="12" y1="16" x2="12.01" y2="16" />
                        </svg>
                      )}
                    </div>
                    <div>
                      <h4>
                        {profile?.email_verified
                          ? 'Your email is verified'
                          : 'Your email is not verified'}
                      </h4>
                      <p>
                        {profile?.email_verified
                          ? 'You have full access to all features.'
                          : 'Please verify your email to access all features.'}
                      </p>
                    </div>
                  </div>
                  {!profile?.email_verified && (
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={handleResendVerification}
                    >
                      Resend Verification Email
                    </button>
                  )}
                </div>
              )}

              {activeTab === 'danger' && (
                <form onSubmit={handleAccountDelete} className="settings-form danger-zone">
                  <h3>Delete Account</h3>
                  <p className="danger-warning">
                    Once you delete your account, there is no going back. All your detections,
                    feedback, and shared links will be permanently removed.
                  </p>
                  <div className="form-group">
                    <label>Confirm with your password</label>
                    <input
                      type="password"
                      value={deleteForm.password}
                      onChange={e => setDeleteForm({ password: e.target.value })}
                      placeholder="Enter your password"
                    />
                  </div>
                  <button
                    type="submit"
                    className="btn btn-danger"
                    disabled={saving || !deleteForm.password}
                  >
                    {saving ? 'Deleting...' : 'Delete My Account'}
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </div>

      <Footer />
    </>
  )
}