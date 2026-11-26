import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { isLoggedIn, logout } from '../api.js'

export default function Navbar() {
  const navigate = useNavigate()
  const [loggedIn, setLoggedIn] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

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
    setMobileNavOpen(false)
    navigate('/')
  }

  function closeMobileNav() {
    setMobileNavOpen(false)
  }

  return (
    <nav className="nav">
      <div className="container">
        <Link to="/" className="nav-logo">
          <span className="waveform" aria-hidden="true">
            <span></span><span></span><span></span><span></span><span></span>
          </span>
          TRUEVOICE
        </Link>

        <div id="primary-navigation" className={`nav-links ${mobileNavOpen ? 'is-open' : ''}`}>
          <Link to="/detect" onClick={closeMobileNav}>Detect Studio</Link>
          <Link to="/forensics" onClick={closeMobileNav}>Forensics</Link>
          {loggedIn && <Link to="/dashboard" onClick={closeMobileNav}>Dashboard</Link>}
        </div>

        <div className="nav-actions">
          <button
            type="button"
            className={`nav-menu-toggle ${mobileNavOpen ? 'is-open' : ''}`}
            aria-label={mobileNavOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileNavOpen}
            aria-controls="primary-navigation"
            onClick={() => setMobileNavOpen((open) => !open)}
          >
            <span></span><span></span>
          </button>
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
              <Link to="/login" className="btn btn-ghost nav-login">Log in</Link>
              <Link to="/register" className="btn btn-primary nav-register">Register</Link>
            </>
          )}
        </div>
      </div>
    </nav>
  )
}
