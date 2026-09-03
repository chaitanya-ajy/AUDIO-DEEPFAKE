import { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import WaveformPlayer from '../components/WaveformPlayer.jsx'
import SpectrogramChart from '../components/SpectrogramChart.jsx'
import FeedbackModal from '../components/FeedbackModal.jsx'
import ShareModal from '../components/ShareModal.jsx'
import { getSpectrogram, isLoggedIn } from '../api.js'

export default function Result() {
  const location = useLocation()
  const navigate = useNavigate()
  const { result, fileName, audioUrl } = location.state || {}

  const [activeTab, setActiveTab] = useState('overview')
  const [spectrogramData, setSpectrogramData] = useState(null)
  const [loadingSpectrogram, setLoadingSpectrogram] = useState(false)
  const [showFeedback, setShowFeedback] = useState(false)
  const [showShare, setShowShare] = useState(false)

  useEffect(() => {
    if (result?.id && activeTab === 'spectrogram') {
      loadSpectrogram()
    }
  }, [activeTab, result?.id])

  async function loadSpectrogram() {
    setLoadingSpectrogram(true)
    try {
      const data = await getSpectrogram(result.id)
      setSpectrogramData(data)
    } catch (err) {
      console.error('Failed to load spectrogram:', err)
    } finally {
      setLoadingSpectrogram(false)
    }
  }

  if (!result) {
    return (
      <>
        <Navbar />
        <div className="result-shell">
          <div className="container">
            <div className="detect-head">
              <div className="section-label">Result</div>
              <h1>No result to show</h1>
              <p>Analyze a clip first to see its prediction here.</p>
            </div>
            <div className="result-actions">
              <Link to="/detect" className="btn btn-primary">Go to detection</Link>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  const isFake = result.prediction === 'fake'
  const predictionLabel = isFake ? 'Synthetic (AI-generated)' : 'Authentic'
  const probabilities = [
    { label: 'Synthetic', value: result.probabilities.fake, kind: 'fake' },
    { label: 'Authentic', value: result.probabilities.real, kind: 'real' },
  ]

  function formatDuration(seconds) {
    if (!seconds && seconds !== 0) return '—'
    const m = Math.floor(seconds / 60)
    const s = Math.round(seconds % 60)
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }

  return (
    <>
      <Navbar />

      <div className="result-shell">
        <div className="container">
          <div className="detect-head">
            <div className="section-label">Result</div>
            <h1>Analysis complete</h1>
            <p>Here's what the model found for your uploaded clip.</p>
          </div>

          <div className="result-tabs">
            <button
              className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              Overview
            </button>
            <button
              className={`tab-btn ${activeTab === 'spectrogram' ? 'active' : ''}`}
              onClick={() => setActiveTab('spectrogram')}
            >
              Spectrogram
            </button>
          </div>

          {activeTab === 'overview' && (
            <>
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
                      <span>{fileName || result.file_name}</span>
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
                      <span>Just now</span>
                    </div>
                  </div>
                </div>

                <div className="result-card">
                  <h3>Probability breakdown</h3>
                  <div className="prob-bars">
                    {probabilities.map((p) => (
                      <div key={p.label}>
                        <div className="prob-item-label">
                          <span>{p.label}</span>
                          <span>{p.value}%</span>
                        </div>
                        <div className="prob-track">
                          <div
                            className={`prob-fill ${p.kind}`}
                            style={{ width: `${p.value}%` }}
                          ></div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {audioUrl && (
                    <div style={{ marginTop: 24 }}>
                      <h3>Play audio</h3>
                      <WaveformPlayer
                        data={{ waveform: [], duration_seconds: result.duration_seconds }}
                        audioUrl={audioUrl}
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="result-actions">
                {isLoggedIn() && (
                  <>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => setShowFeedback(true)}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: 6 }}>
                        <path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z" />
                      </svg>
                      Rate Prediction
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => setShowShare(true)}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: 6 }}>
                        <circle cx="18" cy="5" r="3" />
                        <circle cx="6" cy="12" r="3" />
                        <circle cx="18" cy="19" r="3" />
                        <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
                        <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
                      </svg>
                      Share
                    </button>
                  </>
                )}
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => navigate('/detect')}
                >
                  Analyze another file
                </button>
              </div>
            </>
          )}

          {activeTab === 'spectrogram' && (
            <div className="spectrogram-view">
              {loadingSpectrogram ? (
                <div className="loading-state">
                  <div className="spinner" />
                  <p>Loading spectrogram...</p>
                </div>
              ) : spectrogramData?.spectrogram ? (
                <div className="result-card">
                  <h3>Frequency Analysis</h3>
                  <p style={{ marginBottom: 16, fontSize: 13.5 }}>
                    Spectrogram showing frequency content over time.
                    Brighter regions indicate higher energy at those frequencies.
                  </p>
                  <SpectrogramChart
                    data={spectrogramData}
                    width={600}
                    height={250}
                  />
                  <div className="spectrogram-stats">
                    <div className="stat-row">
                      <span>Duration</span>
                      <span>{spectrogramData.duration_seconds?.toFixed(2)}s</span>
                    </div>
                    <div className="stat-row">
                      <span>Sample rate</span>
                      <span>{(spectrogramData.sample_rate / 1000).toFixed(1)} kHz</span>
                    </div>
                    <div className="stat-row">
                      <span>Mel bands</span>
                      <span>{spectrogramData.n_mels}</span>
                    </div>
                    <div className="stat-row">
                      <span>Time frames</span>
                      <span>{spectrogramData.time_frames}</span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="result-card">
                  <p>Spectrogram not available for this detection.</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {showFeedback && (
        <FeedbackModal
          detection={result}
          onClose={() => setShowFeedback(false)}
          onSuccess={() => {
            // Optional: refresh data
          }}
        />
      )}

      {showShare && (
        <ShareModal
          detection={result}
          onClose={() => setShowShare(false)}
        />
      )}

      <Footer />
    </>
  )
}