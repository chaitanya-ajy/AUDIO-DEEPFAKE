import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'

const API_URL = import.meta.env.VITE_API_URL || ''

export default function SharedResult() {
  const { shareId } = useParams()
  const navigate = useNavigate()
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    loadSharedResult()
  }, [shareId])

  async function loadSharedResult() {
    try {
      const res = await fetch(`${API_URL}/api/public/shared/${shareId}`)
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        const msg = errData.detail?.error || (typeof errData.detail === 'string' ? errData.detail : '') || errData.error
        throw new Error(msg || 'Failed to load shared result')
      }
      const data = await res.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function formatDuration(seconds) {
    if (!seconds && seconds !== 0) return '—'
    const m = Math.floor(seconds / 60)
    const s = Math.round(seconds % 60)
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="result-shell">
          <div className="container">
            <div className="loading-state">
              <div className="spinner" />
              <p>Loading shared detection...</p>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  if (error) {
    return (
      <>
        <Navbar />
        <div className="result-shell">
          <div className="container">
            <div className="detect-head">
              <div className="section-label">Shared Detection</div>
              <h1>Not Available</h1>
              <p>{error}</p>
              <button
                className="btn btn-primary"
                onClick={() => navigate('/')}
                style={{ marginTop: 24 }}
              >
                Go to Home
              </button>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  const isFake = result.prediction === 'fake'
  const predictionLabel = isFake ? 'Synthetic (AI-generated)' : 'Authentic'
  const shareInfo = result.share_info || {}

  return (
    <>
      <Navbar />

      <div className="result-shell">
        <div className="container">
          <div className="shared-banner">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="18" cy="5" r="3" />
              <circle cx="6" cy="12" r="3" />
              <circle cx="18" cy="19" r="3" />
              <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
              <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
            </svg>
            Shared Detection · {shareInfo.view_count || 0} views
          </div>

          <div className="detect-head">
            <div className="section-label">{shareInfo.title || 'Detection Result'}</div>
            <h1>Analysis complete</h1>
            <p>This detection was shared with you by another user.</p>
          </div>

          <div className="result-grid">
            <div className="result-card">
              <h3>Prediction</h3>
              <span className={`verdict-badge ${isFake ? 'fake' : 'real'}`}>
                <span className="waveform static" aria-hidden="true">
                  <span></span><span></span><span></span>
                </span>
                {predictionLabel}
              </span>

              <div className="confidence-num">{result.confidence}%</div>
              <p style={{ marginTop: 6, fontSize: 13.5 }}>Confidence score</p>
              <div className="confidence-bar">
                <div className="confidence-fill" style={{ width: `${result.confidence}%` }}></div>
              </div>

              <div style={{ marginTop: 26 }}>
                <div className="meta-row">
                  <span>File</span>
                  <span>{result.file_name}</span>
                </div>
                <div className="meta-row">
                  <span>Duration</span>
                  <span>{formatDuration(result.duration_seconds)}</span>
                </div>
                <div className="meta-row">
                  <span>Sample rate</span>
                  <span>{result.sample_rate ? `${(result.sample_rate / 1000).toFixed(1)} kHz` : '—'}</span>
                </div>
                <div className="meta-row">
                  <span>Analyzed</span>
                  <span>{new Date(result.created_at).toLocaleString()}</span>
                </div>
              </div>
            </div>

            <div className="result-card">
              <h3>Probability breakdown</h3>
              <div className="prob-bars">
                <div>
                  <div className="prob-item-label">
                    <span>Synthetic</span>
                    <span>{result.probabilities.fake}%</span>
                  </div>
                  <div className="prob-track">
                    <div className="prob-fill fake" style={{ width: `${result.probabilities.fake}%` }}></div>
                  </div>
                </div>
                <div>
                  <div className="prob-item-label">
                    <span>Authentic</span>
                    <span>{result.probabilities.real}%</span>
                  </div>
                  <div className="prob-track">
                    <div className="prob-fill real" style={{ width: `${result.probabilities.real}%` }}></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="result-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => navigate('/detect')}
            >
              Analyze Your Own Audio
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => navigate('/')}
            >
              Back to Home
            </button>
          </div>
        </div>
      </div>

      <Footer />
    </>
  )
}