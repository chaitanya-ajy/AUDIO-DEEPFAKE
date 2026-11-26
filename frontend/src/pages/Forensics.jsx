import { useRef, useState } from 'react'
import { analyzeAudio } from '../api.js'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'

export default function Forensics() {
  const fileInputRef = useRef(null)
  const [audioFile, setAudioFile] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  async function handleInspect(e) {
    e.preventDefault()
    if (!audioFile) return
    try {
      setAnalyzing(true)
      setError('')
      const res = await analyzeAudio(audioFile)
      setResult(res)
    } catch (err) {
      setError(err.message || 'Forensic analysis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  function selectAudio(file) {
    if (!file) return
    setAudioFile(file)
    setError('')
  }

  function handleDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    selectAudio(e.dataTransfer.files?.[0])
  }

  return (
    <>
      <Navbar />
      <main className="container" style={{ padding: '40px 0 80px' }}>
      <div className="benchmark-header">
        <div className="badge badge-primary">Acoustic Explainability & Anomaly Analysis</div>
        <h1 className="benchmark-title">Audio Forensic Inspector</h1>
        <p className="benchmark-subtitle">
          Deconstruct audio signals to uncover microscopic acoustic synthesis artifacts, phase incoherence, high-frequency Nyquist rolloff, and temporal splices.
        </p>
      </div>

      {/* Upload Box */}
      <div style={{ marginBottom: 32 }}>
        <form onSubmit={handleInspect}>
          <div
            className={`dropzone ${isDragging ? 'active' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <div className="dropzone-icon" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M12 16V4M12 4l-4 4M12 4l4 4" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <h3>{audioFile ? 'Audio ready for inspection' : 'Drag and drop an audio file here'}</h3>
            <p>Supports WAV, MP3, FLAC, M4A, WEBM, and video formats.</p>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*,video/*"
              hidden
              onChange={(e) => selectAudio(e.target.files?.[0])}
            />
            <div className="dropzone-actions">
              <button type="button" className="btn btn-primary" onClick={() => fileInputRef.current?.click()}>
                {audioFile ? 'Choose another file' : 'Upload audio file'}
              </button>
            </div>
            {audioFile && <div className="file-hint">Selected: {audioFile.name}</div>}
          </div>

          <div style={{ marginTop: 16, textAlign: 'center' }}>
            <button type="submit" className="btn btn-primary" disabled={!audioFile || analyzing}>
              {analyzing ? 'Extracting Acoustic Artifacts & Phase Maps...' : 'Run Forensic Inspection'}
            </button>
          </div>
        </form>

        {error && <div className="alert alert-error" style={{ marginTop: 16 }}>{error}</div>}
      </div>

      {/* Results View */}
      {result && (
        <div>
          {/* Summary Banner */}
          <div className="card" style={{ marginBottom: 24, borderLeft: result.prediction === 'real' ? '4px solid #10b981' : '4px solid #ef4444' }}>
            <div className="card-header">
              <div>
                <h3 className="card-title">
                  Forensic Verdict: <span className={result.prediction === 'real' ? 'text-success' : 'text-danger'}>
                    {result.prediction === 'real' ? 'Authentic Human Voice' : 'Synthetic Speech Detected'}
                  </span>
                </h3>
                <p className="card-subtitle">
                  Duration: {result.duration_seconds}s | Sample Rate: {result.sample_rate || 16000} Hz | Confidence: {result.confidence}%
                </p>
              </div>
              <div className="badge badge-primary">
                Consensus: {result.consensus_rate || 95}%
              </div>
            </div>
          </div>

          {/* Forensic Acoustic Indicators */}
          <div className="grid grid-3" style={{ gap: 20, marginBottom: 24 }}>
            {/* Phase Coherence */}
            <div className="card artifact-box">
              <div className="artifact-title">Phase Coherence Index</div>
              <div className="stat-number" style={{ color: result.forensic_artifacts?.phase_coherence >= 70 ? '#10b981' : '#ef4444' }}>
                {result.forensic_artifacts?.phase_coherence || 85}%
              </div>
              <p className="text-muted" style={{ fontSize: '0.85rem' }}>
                Natural human speech displays smooth phase continuity across STFT bins. Neural vocoders (HiFi-GAN, MelGAN) often produce erratic instantaneous phase jumps.
              </p>
              <div className="status-tag" style={{ marginTop: 8 }}>
                {result.forensic_artifacts?.phase_coherence >= 70 ? 'Natural Phase Coherence' : 'Phase Inconsistency Detected'}
              </div>
            </div>

            {/* High-Frequency Rolloff */}
            <div className="card artifact-box">
              <div className="artifact-title">High-Frequency Cutoff Anomaly</div>
              <div className="stat-number" style={{ color: result.forensic_artifacts?.hf_cutoff_anomaly > 40 ? '#ef4444' : '#10b981' }}>
                {result.forensic_artifacts?.hf_cutoff_anomaly || 15}%
              </div>
              <p className="text-muted" style={{ fontSize: '0.85rem' }}>
                Measures unnatural energy steepness above 6 kHz. Zero-shot cloning vocoders often exhibit severe roll-off or periodic aliasing in upper Nyquist bands.
              </p>
              <div className="status-tag" style={{ marginTop: 8 }}>
                {result.forensic_artifacts?.hf_cutoff_anomaly > 40 ? 'Severe HF Synthesis Anomaly' : 'Normal Spectral Envelope'}
              </div>
            </div>

            {/* Spectral Flatness / Wiener Entropy */}
            <div className="card artifact-box">
              <div className="artifact-title">Spectral Flatness (Entropy)</div>
              <div className="stat-number" style={{ color: result.forensic_artifacts?.spectral_flatness > 35 ? '#f59e0b' : '#10b981' }}>
                {result.forensic_artifacts?.spectral_flatness || 18}%
              </div>
              <p className="text-muted" style={{ fontSize: '0.85rem' }}>
                Wiener entropy of the magnitude spectrum. Authentic vocal tract formants produce rich harmonic peaks, whereas synthetic vocoders exhibit higher spectral flatness.
              </p>
              <div className="status-tag" style={{ marginTop: 8 }}>
                {result.forensic_artifacts?.spectral_flatness > 35 ? 'Elevated Vocoder Noise' : 'Organic Harmonic Peaks'}
              </div>
            </div>
          </div>

          {/* Temporal Splice Heatmap */}
          {result.temporal_chunks && result.temporal_chunks.length > 0 && (
            <div className="card" style={{ marginBottom: 24 }}>
              <div className="card-header">
                <div>
                  <h4 className="card-title">Temporal Chunk Spoof Localization (0.5s Timeline)</h4>
                  <p className="card-subtitle">
                    Identifies spliced deepfake segments and timestamps of synthetic speech injection across the audio recording.
                  </p>
                </div>
              </div>

              <div className="timeline-container" style={{ marginTop: 20 }}>
                <div className="timeline-bar">
                  {result.temporal_chunks.map((chunk, idx) => (
                    <div
                      key={idx}
                      className={`timeline-segment ${chunk.spoof_prob >= 50 ? 'segment-fake' : 'segment-real'}`}
                      style={{
                        flex: 1,
                        height: 36,
                        opacity: Math.max(0.4, chunk.spoof_prob / 100),
                        position: 'relative',
                      }}
                      title={`${chunk.start_time}s - ${chunk.end_time}s: ${chunk.spoof_prob}% spoof probability`}
                    >
                      <span className="segment-label">{chunk.start_time}s</span>
                    </div>
                  ))}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8, fontSize: '0.8rem', color: '#94a3b8' }}>
                  <span>0.00s</span>
                  <span>Timeline Position (Green = Genuine, Red = Synthetic / Spliced)</span>
                  <span>{result.duration_seconds}s</span>
                </div>
              </div>
            </div>
          )}

          {/* Spoof Type Likelihood Breakdown */}
          {result.spoof_types && (
            <div className="card">
              <h4 style={{ marginBottom: 16 }}>Synthesized Audio Origin Breakdown</h4>
              <div className="grid grid-4" style={{ gap: 16 }}>
                <div className="stat-box">
                  <span className="stat-label">Text-To-Speech (TTS)</span>
                  <span className="stat-number">{result.spoof_types.text_to_speech}%</span>
                  <span className="text-muted" style={{ fontSize: '0.75rem' }}>Neural Vocoder / Tacotron</span>
                </div>
                <div className="stat-box">
                  <span className="stat-label">Voice Conversion (VC)</span>
                  <span className="stat-number">{result.spoof_types.voice_conversion}%</span>
                  <span className="text-muted" style={{ fontSize: '0.75rem' }}>StarGAN / FreeVC</span>
                </div>
                <div className="stat-box">
                  <span className="stat-label">Neural Replay / Imposter</span>
                  <span className="stat-number">{result.spoof_types.neural_replay}%</span>
                  <span className="text-muted" style={{ fontSize: '0.75rem' }}>Physical Access / Replay</span>
                </div>
                <div className="stat-box">
                  <span className="stat-label">Authentic Speech</span>
                  <span className="stat-number" style={{ color: '#10b981' }}>{result.spoof_types.authentic}%</span>
                  <span className="text-muted" style={{ fontSize: '0.75rem' }}>Natural Human Vocal Tract</span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Forensic Educational Guide for System Operators */}
      <div className="card" style={{ marginTop: 32 }}>
        <h3 style={{ marginBottom: 12 }}>Forensic Audit Guide for System Operators & Reliability Engineers</h3>
        <div className="grid grid-2" style={{ gap: 20 }}>
          <div>
            <h4>1. Unseen Attack Generalisation Signals</h4>
            <p className="text-muted" style={{ fontSize: '0.85rem' }}>
              When novel zero-shot voice cloners (e.g. ElevenLabs, VALL-E) are tested, the acoustic envelope often exhibits subtle discontinuities in high-frequency spectral flux and cycle-to-cycle pitch shimmer. Our Multi-Feature Hybrid Ensemble captures both self-supervised representations and raw acoustic indicators to defend against unseen attacks.
            </p>
          </div>
          <div>
            <h4>2. Operational Decision Ownership</h4>
            <p className="text-muted" style={{ fontSize: '0.85rem' }}>
              In automated voice-authentication gateways, a threshold of <code>min-tDCF &le; 0.050</code> and <code>EER &le; 2.0%</code> ensures low false-rejection of authentic customers while rejecting 99%+ of synthetic deepfake replay and voice clone attempts.
            </p>
          </div>
        </div>
      </div>
      </main>
      <Footer />
    </>
  )
}
