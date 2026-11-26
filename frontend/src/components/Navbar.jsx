import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { isLoggedIn, logout } from '../api.js'

export default function Navbar() {
  const navigate = useNavigate()
  const [loggedIn, setLoggedIn] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  useEffect(() => {
    const syncAuthState = () => setLoggedIn(isLoggedIn())
    syncAuthState()
    window.addEventListener('authchange', syncAuthState)
    return () => window.removeEventListener('authchange', syncAuthState)
  }, [])

  function handleLogout() {
    logout()
    setLoggedIn(false)
    setUserMenuOpen(false)
    navigate('/')
  }

  return (
    <nav className="nav">
      <div className="container">
        <Link to="/" className="nav-logo">
          <span className="waveform" aria-hidden="true">
            <span></span><span></span><span></span><span></span><span></span>
          </span>
          Veritone
        </Link>

        <div className="nav-links">
          <Link to="/">Home</Link>
          <Link to="/detect">Detect Studio</Link>
          <Link to="/benchmarks">Benchmarks & Generalisation</Link>
          <Link to="/forensics">Forensic Inspector</Link>
          <Link to="/model-card">Model Card</Link>
          {loggedIn && <Link to="/dashboard">Dashboard</Link>}
        </div>

        <div className="nav-actions">
          {loggedIn ? (
            <div className="user-menu">
              <button
                className="user-menu-btn"
                onClick={() => setUserMenuOpen(!userMenuOpen)}
              >
                <span className="user-avatar">U</span>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polyline points="6 9 12 15 18 9" />
                </svg>
              </button>
              {userMenuOpen && (
                <div className="user-menu-dropdown">
                  <Link to="/dashboard" className="user-menu-item" onClick={() => setUserMenuOpen(false)}>
                    Dashboard
                  </Link>
                  <Link to="/settings" className="user-menu-item" onClick={() => setUserMenuOpen(false)}>
                    Settings
                  </Link>
                  <button className="user-menu-item" onClick={handleLogout}>
                    Log out
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost">Log in</Link>
              <Link to="/register" className="btn btn-primary">Register</Link>
            </>
          )}
        </div>
      </div>
    </nav>
  )
}
