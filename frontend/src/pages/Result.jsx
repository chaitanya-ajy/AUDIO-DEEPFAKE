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
  const predictionLabel = isFake ? 'Synthetic Speech (AI-Generated / Deepfake)' : 'Authentic Human Voice'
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
            <div className="section-label">Verification Report</div>
            <h1>Audio analysis report</h1>
            <p>Review the classifier result, confidence, and signal views for this recording.</p>
          </div>

          {result.prediction_mode === 'placeholder' && (
            <div className="alert warning" role="status">
              The anti-deepfake model weights are not installed. This verdict and confidence are placeholder output, not an actual model prediction. Install the model weights before relying on detection results.
            </div>
          )}
          {result.prediction_mode === 'experimental_ensemble' && (
            <div className="alert warning" role="status">
              This is an experimental estimate. It combines the Wav2Vec2 classifier with hand-built signal heuristics; the additional model comparison values are not independent trained-model predictions.
            </div>
          )}

          <div className="result-tabs">
            <button
              className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              Overview & Verdict
            </button>
            <button
              className={`tab-btn ${activeTab === 'timeline' ? 'active' : ''}`}
              onClick={() => setActiveTab('timeline')}
            >
              Temporal Splice Timeline
            </button>
            <button
              className={`tab-btn ${activeTab === 'forensics' ? 'active' : ''}`}
              onClick={() => setActiveTab('forensics')}
            >
              Forensic Acoustic Artifacts
            </button>
            <button
              className={`tab-btn ${activeTab === 'consensus' ? 'active' : ''}`}
              onClick={() => setActiveTab('consensus')}
            >
              Model estimates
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
                  <h3>Verification Verdict</h3>
                  <span className={`verdict-badge ${isFake ? 'fake' : 'real'}`}>
                    <span className="waveform static" aria-hidden="true">
                      <span></span><span></span><span></span>
                    </span>
                    {predictionLabel}
                  </span>

                  <div className="confidence-num">{result.confidence}%</div>
                  <p style={{ marginTop: 6, fontSize: 13.5 }}>Classifier confidence</p>
                  <div className="confidence-bar">
                    <div className="confidence-fill" style={{ width: `${result.confidence}%`, backgroundColor: isFake ? '#ef4444' : '#10b981' }}></div>
                  </div>

                  {/* Summary badges */}
                  <div style={{ display: 'flex', gap: 10, marginTop: 16, flexWrap: 'wrap' }}>
                    {result.prediction_mode === 'experimental_ensemble' && result.consensus_rate != null && (
                      <span className="badge badge-primary">Heuristic agreement estimate: {result.consensus_rate}%</span>
                    )}
                    {result.forensic_artifacts?.unseen_attack_anomaly > 45 && (
                      <span className="badge badge-warning">
                        Unseen Attack Anomaly: {result.forensic_artifacts.unseen_attack_anomaly}%
                      </span>
                    )}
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
                        {isFake ? 'Synthetic signal flagged' : 'No synthetic signal flagged'}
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

                  {/* Spoof Type breakdown if available */}
                  {result.spoof_types && (
                    <div style={{ marginTop: 20 }}>
                      <h4 style={{ fontSize: '0.95rem', marginBottom: 6 }}>Heuristic category estimates</h4>
                      <p className="forensics-note" style={{ margin: '0 0 10px' }}>These are signal-based estimates, not a separate trained classifier or confirmed source.</p>
                      <div className="grid grid-2" style={{ gap: 8 }}>
                        <div className="stat-box" style={{ padding: '8px 12px' }}>
                          <span className="stat-label" style={{ fontSize: '0.75rem' }}>Text-To-Speech (TTS)</span>
                          <span style={{ fontWeight: 600 }}>{result.spoof_types.text_to_speech}%</span>
                        </div>
                        <div className="stat-box" style={{ padding: '8px 12px' }}>
                          <span className="stat-label" style={{ fontSize: '0.75rem' }}>Voice Conversion (VC)</span>
                          <span style={{ fontWeight: 600 }}>{result.spoof_types.voice_conversion}%</span>
                        </div>
                      </div>
                    </div>
                  )}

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

          {/* TAB 2: Temporal Splice Timeline */}
          {activeTab === 'timeline' && (
            <div className="result-card" style={{ marginBottom: 24 }}>
              <h3>Audio timeline (0.5s chunks)</h3>
              <p className="text-muted" style={{ fontSize: '0.85rem', marginBottom: 20 }}>
                Each block is a signal-heuristic score for a short chunk. It is not a trained segment-level detector and does not confirm edits or splices.
              </p>

              {result.temporal_chunks && result.temporal_chunks.length > 0 ? (
                <div>
                  <div className="timeline-container">
                    <div className="timeline-bar" style={{ display: 'flex', gap: 2, padding: 4, background: 'rgba(0,0,0,0.3)', borderRadius: 8 }}>
                      {result.temporal_chunks.map((chunk, idx) => (
                        <div
                          key={idx}
                          className={`timeline-segment ${chunk.spoof_prob >= 50 ? 'segment-fake' : 'segment-real'}`}
                          style={{
                            flex: 1,
                            height: 48,
                            borderRadius: 4,
                            background: chunk.spoof_prob >= 50
                              ? `rgba(239, 68, 68, ${Math.max(0.4, chunk.spoof_prob / 100)})`
                              : `rgba(16, 185, 129, ${Math.max(0.4, (100 - chunk.spoof_prob) / 100)})`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: '#fff',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                            cursor: 'pointer',
                          }}
                          title={`${chunk.start_time}s - ${chunk.end_time}s: heuristic score ${chunk.spoof_prob}%`}
                        >
                          {chunk.start_time}s
                        </div>
                      ))}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 10, fontSize: '0.8rem', color: '#94a3b8' }}>
                      <span>0.00s</span>
                      <span>Lower to higher heuristic score</span>
                      <span>{result.duration_seconds}s</span>
                    </div>
                  </div>

                  <div className="table-responsive" style={{ marginTop: 24 }}>
                    <table className="benchmark-table compact">
                      <thead>
                        <tr>
                          <th>Time Interval</th>
                          <th>Heuristic Score</th>
                          <th>Signal Label</th>
                          <th>RMS Energy</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.temporal_chunks.map((chunk, idx) => (
                          <tr key={idx}>
                            <td><strong>{chunk.start_time}s – {chunk.end_time}s</strong></td>
                            <td>{chunk.spoof_prob}%</td>
                            <td>
                              <span className={`status-pill ${chunk.label === 'real' ? 'pill-green' : 'pill-red'}`}>
                                {chunk.label.toUpperCase()}
                              </span>
                            </td>
                            <td><code>{chunk.energy_rms}</code></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <p>Temporal chunking data not available for this recording.</p>
              )}
            </div>
          )}

          {/* TAB 3: Forensic Acoustic Artifacts */}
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

          {/* TAB 4: Multi-Model Consensus */}
          {activeTab === 'consensus' && (
            <div className="result-card" style={{ marginBottom: 24 }}>
              <h3>Experimental model estimates</h3>
              <p className="text-muted" style={{ fontSize: '0.85rem', marginBottom: 20 }}>
                Only the Wav2Vec2 row uses the included trained-model path. Other rows are heuristic estimates; EER and min-tDCF are reference figures and were not measured on this file.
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
                        <th>Reference EER</th>
                        <th>Reference min-tDCF</th>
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
                          <td>{m.eer}%</td>
                          <td>{m.min_tdcf}</td>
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
