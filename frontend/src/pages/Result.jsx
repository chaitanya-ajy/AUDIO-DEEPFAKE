import { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import WaveformPlayer from '../components/WaveformPlayer.jsx'
import SpectrogramChart from '../components/SpectrogramChart.jsx'
import FeedbackModal from '../components/FeedbackModal.jsx'
import ShareModal from '../components/ShareModal.jsx'
import { downloadDetectionReport, getSpectrogram, isLoggedIn } from '../api.js'

export default function Result() {
  const location = useLocation()
  const navigate = useNavigate()
  const { result, fileName, audioUrl } = location.state || {}

  const [activeTab, setActiveTab] = useState('overview')
  const [spectrogramData, setSpectrogramData] = useState(null)
  const [loadingSpectrogram, setLoadingSpectrogram] = useState(false)
  const [spectrogramError, setSpectrogramError] = useState(null)
  const [showFeedback, setShowFeedback] = useState(false)
  const [showShare, setShowShare] = useState(false)
  const [reportLoading, setReportLoading] = useState(false)
  const [reportError, setReportError] = useState('')

  useEffect(() => {
    if (result?.id && activeTab === 'spectrogram') {
      loadSpectrogram()
    }
  }, [activeTab, result?.id])

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl)
  }, [audioUrl])

  async function loadSpectrogram() {
    setLoadingSpectrogram(true)
    setSpectrogramError(null)
    try {
      const data = await getSpectrogram(result.id)
      setSpectrogramData(data)
    } catch (err) {
      console.error('Failed to load spectrogram:', err)
      setSpectrogramError(err.message || 'Spectrogram not available for this detection.')
    } finally {
      setLoadingSpectrogram(false)
    }
  }

  async function handleDownloadReport() {
    if (!result?.id) return
    setReportError('')
    setReportLoading(true)
    try {
      await downloadDetectionReport(result.id)
    } catch (err) {
      setReportError(err.message || 'Could not download this report.')
    } finally {
      setReportLoading(false)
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
              <p>Analyze a clip first in the Detection Studio.</p>
            </div>
            <div className="result-actions">
              <Link to="/detect" className="btn btn-primary">Go to detection studio</Link>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  const isFake = result.prediction === 'fake'
  const predictionLabel = isFake ? 'Likely synthetic speech' : 'Likely authentic voice'
  const probReal = result.prob_real ?? result.probabilities?.real ?? (isFake ? 100 - result.confidence : result.confidence)
  const probFake = result.prob_fake ?? result.probabilities?.fake ?? (isFake ? result.confidence : 100 - result.confidence)

  const probabilities = [
    { label: 'Synthetic (Spoof)', value: probFake, kind: 'fake' },
    { label: 'Authentic (Bonafide)', value: probReal, kind: 'real' },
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
            <div className="section-label">Model Estimate</div>
            <h1>Audio analysis report</h1>
            <p>Review the classifier result, confidence, and signal views for this recording.</p>
          </div>

          <div className="result-tabs">
            <button
              className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              Overview & Verdict
            </button>
            <button
              className={`tab-btn ${activeTab === 'forensics' ? 'active' : ''}`}
              onClick={() => setActiveTab('forensics')}
            >
              Forensic Acoustic Artifacts
            </button>
            <button
              className={`tab-btn ${activeTab === 'classifier' ? 'active' : ''}`}
              onClick={() => setActiveTab('classifier')}
            >
              Classifier output
            </button>
            <button
              className={`tab-btn ${activeTab === 'spectrogram' ? 'active' : ''}`}
              onClick={() => setActiveTab('spectrogram')}
            >
              Spectrogram
            </button>
          </div>

          {/* TAB 1: Overview */}
          {activeTab === 'overview' && (
            <>
              <div className="result-grid">
                <div className="result-card">
                  <h3>Classifier Estimate</h3>
                  <span className={`verdict-badge ${isFake ? 'fake' : 'real'}`}>
                    <span className="waveform static" aria-hidden="true">
                      <span></span><span></span><span></span>
                    </span>
                    {predictionLabel}
                  </span>

                  <div className="confidence-num">{result.confidence}%</div>
                  <p style={{ marginTop: 6, fontSize: 13.5 }}>Classifier confidence</p>
                  <p className="text-muted" style={{ marginTop: 12, fontSize: 13 }}>
                    This is a model estimate, not proof. Real recordings can be flagged as synthetic, and synthetic audio can be missed.
                  </p>
                  <div className="confidence-bar">
                    <div className="confidence-fill" style={{ width: `${result.confidence}%`, backgroundColor: isFake ? '#ef4444' : '#10b981' }}></div>
                  </div>

                  <div style={{ marginTop: 24 }}>
                    <div className="meta-row">
                      <span>File Name</span>
                      <span>{fileName || result.file_name}</span>
                    </div>
                    <div className="meta-row">
                      <span>Duration</span>
                      <span>
                        {result.duration_seconds != null
                          ? `${formatDuration(result.duration_seconds)} (${result.duration_seconds}s)`
                          : '—'}
                      </span>
                    </div>
                    <div className="meta-row">
                      <span>Sampling Rate</span>
                      <span>{result.sample_rate ? `${(result.sample_rate / 1000).toFixed(1)} kHz` : '16.0 kHz'}</span>
                    </div>
                    <div className="meta-row">
                      <span>Acceptance Status</span>
                      <span style={{ color: isFake ? '#ef4444' : '#10b981', fontWeight: 600 }}>
                        {isFake ? 'Possible synthetic signal flagged' : 'No synthetic signal flagged'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="result-card">
                  <h3>Probability Breakdown</h3>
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
                      <h3>Playback Audio</h3>
                      <WaveformPlayer
                        data={spectrogramData}
                        audioUrl={audioUrl}
                      />
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {/* Signal-derived forensic indicators */}
          {activeTab === 'forensics' && (
            <div className="result-card" style={{ marginBottom: 24 }}>
              <h3>Signal-derived indicators</h3>
              <p className="text-muted" style={{ fontSize: '0.85rem', marginBottom: 20 }}>
                Acoustic measurements computed from this recording. They describe signal properties; they do not prove whether a voice is synthetic.
              </p>

              <div className="grid grid-3" style={{ gap: 16 }}>
                <div className="artifact-box">
                  <div className="artifact-title">Phase Coherence Index</div>
                  <div className="stat-number" style={{ color: result.forensic_artifacts?.phase_coherence >= 70 ? '#10b981' : '#ef4444' }}>
                    {result.forensic_artifacts?.phase_coherence ?? '—'}{result.forensic_artifacts?.phase_coherence != null ? '%' : ''}
                  </div>
                  <p className="text-muted" style={{ fontSize: '0.8rem' }}>
                    A phase-continuity measurement across short-time frequency bins.
                  </p>
                </div>

                <div className="artifact-box">
                  <div className="artifact-title">High-Frequency Cutoff Anomaly</div>
                  <div className="stat-number" style={{ color: result.forensic_artifacts?.hf_cutoff_anomaly > 40 ? '#ef4444' : '#10b981' }}>
                    {result.forensic_artifacts?.hf_cutoff_anomaly ?? '—'}{result.forensic_artifacts?.hf_cutoff_anomaly != null ? '%' : ''}
                  </div>
                  <p className="text-muted" style={{ fontSize: '0.8rem' }}>
                    A relative high-frequency energy measurement in the resampled audio.
                  </p>
                </div>

                <div className="artifact-box">
                  <div className="artifact-title">Spectral Flatness (Entropy)</div>
                  <div className="stat-number" style={{ color: result.forensic_artifacts?.spectral_flatness > 30 ? '#f59e0b' : '#10b981' }}>
                    {result.forensic_artifacts?.spectral_flatness ?? '—'}{result.forensic_artifacts?.spectral_flatness != null ? '%' : ''}
                  </div>
                  <p className="text-muted" style={{ fontSize: '0.8rem' }}>
                    A spectral measure of noise-like versus tonal energy.
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Trained classifier output */}
          {activeTab === 'classifier' && (
            <div className="result-card" style={{ marginBottom: 24 }}>
              <h3>Classifier output</h3>
              <p className="text-muted" style={{ fontSize: '0.85rem', marginBottom: 20 }}>
                This table shows the classifier result for this file. Benchmark metrics are not computed per upload and are not included here.
              </p>

              {result.models ? (
                <div className="table-responsive">
                  <table className="benchmark-table">
                    <thead>
                      <tr>
                        <th>Classifier / estimate</th>
                        <th>Prediction</th>
                        <th>Confidence</th>
                        <th>Prob Real</th>
                        <th>Prob Fake</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(result.models).map(([key, m]) => (
                        <tr key={key} className={key === 'ensemble' ? 'highlight-row' : ''}>
                          <td><strong>{m.name}</strong></td>
                          <td>
                            <span className={`status-pill ${m.prediction === 'real' ? 'pill-green' : 'pill-red'}`}>
                              {m.prediction.toUpperCase()}
                            </span>
                          </td>
                          <td><strong>{m.confidence}%</strong></td>
                          <td>{m.prob_real}%</td>
                          <td>{m.prob_fake}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p>Consensus model breakdown not loaded.</p>
              )}
            </div>
          )}

          {/* TAB 5: Spectrogram */}
          {activeTab === 'spectrogram' && (
            <div className="spectrogram-view">
              {loadingSpectrogram ? (
                <div className="loading-state">
                  <div className="spinner" />
                  <p>Loading spectrogram...</p>
                </div>
              ) : spectrogramData?.spectrogram ? (
                <div className="result-card">
                  <h3>Frequency Spectrogram Analysis</h3>
                  <p style={{ marginBottom: 16, fontSize: 13.5 }}>
                    Spectrogram showing frequency content over time.
                  </p>
                  <SpectrogramChart
                    data={spectrogramData}
                    width={600}
                    height={250}
                  />
                  <div className="spectrogram-stats" style={{ marginTop: 16 }}>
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
                  <p>{spectrogramError || 'Spectrogram not available for this detection.'}</p>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    style={{ marginTop: 12 }}
                    onClick={loadSpectrogram}
                  >
                    Retry Generation
                  </button>
                </div>
              )}
            </div>
          )}

          <div className="result-actions" style={{ marginTop: 24 }}>
            {isLoggedIn() && (
              <>
                <button type="button" className="btn btn-ghost" onClick={handleDownloadReport} disabled={reportLoading || !result.id}>
                  {reportLoading ? 'Preparing PDF…' : 'Download PDF'}
                </button>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => setShowFeedback(true)}
                >
                  Rate Prediction
                </button>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => setShowShare(true)}
                >
                  Share Link
                </button>
              </>
            )}
            {reportError && <span className="field-error" role="alert">{reportError}</span>}
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => navigate('/detect')}
            >
              Analyze Another Clip
            </button>
          </div>
        </div>
      </div>

      {showFeedback && (
        <FeedbackModal
          detection={result}
          onClose={() => setShowFeedback(false)}
          onSuccess={() => {}}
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
