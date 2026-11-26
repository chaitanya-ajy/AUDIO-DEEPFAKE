import { useEffect, useRef, useState } from 'react'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import WaveformPlayer from '../components/WaveformPlayer.jsx'
import SpectrogramChart from '../components/SpectrogramChart.jsx'
import { analyzeAudio, getSpectrogram } from '../api.js'

function formatDuration(seconds) {
  if (seconds == null || !Number.isFinite(Number(seconds))) return '—'
  const value = Number(seconds)
  const minutes = Math.floor(value / 60)
  const remainingSeconds = Math.floor(value % 60)
  return `${minutes}:${String(remainingSeconds).padStart(2, '0')}`
}

function formatSize(bytes) {
  if (!Number.isFinite(bytes)) return '—'
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function Forensics() {
  const fileInputRef = useRef(null)
  const [audioFile, setAudioFile] = useState(null)
  const [audioUrl, setAudioUrl] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState(null)
  const [spectrogram, setSpectrogram] = useState(null)
  const [spectrogramError, setSpectrogramError] = useState('')
  const [error, setError] = useState('')

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl)
  }, [audioUrl])

  async function handleInspect(e) {
    e.preventDefault()
    if (!audioFile) return
    setAnalyzing(true)
    setError('')
    setResult(null)
    setSpectrogram(null)
    setSpectrogramError('')

    try {
      const analysis = await analyzeAudio(audioFile)
      setResult(analysis)
      if (analysis.id) {
        try {
          setSpectrogram(await getSpectrogram(analysis.id))
        } catch (err) {
          setSpectrogramError(err.message || 'Spectrogram could not be generated.')
        }
      } else {
        setSpectrogramError('This result does not have a saved audio record for spectrogram generation.')
      }
    } catch (err) {
      setError(err.message || 'Forensic analysis failed.')
    } finally {
      setAnalyzing(false)
    }
  }

  function selectAudio(file) {
    if (!file) return
    setAudioFile(file)
    setAudioUrl(URL.createObjectURL(file))
    setResult(null)
    setSpectrogram(null)
    setError('')
  }

  function handleDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    selectAudio(e.dataTransfer.files?.[0])
  }

  const indicators = result?.forensic_artifacts
    ? [
        ['Phase coherence', result.forensic_artifacts.phase_coherence, 'Signal phase continuity indicator'],
        ['High-frequency cutoff anomaly', result.forensic_artifacts.hf_cutoff_anomaly, 'Relative high-frequency energy indicator'],
        ['Spectral flatness', result.forensic_artifacts.spectral_flatness, 'Noise-like versus tonal spectral energy'],
        ['Estimated pitch', result.forensic_artifacts.pitch_f0_hz, 'Approximate fundamental frequency', 'Hz'],
        ['Shimmer index', result.forensic_artifacts.shimmer_index, 'Amplitude-envelope variation indicator'],
      ]
    : []

  return (
    <>
      <Navbar />
      <main className="container forensics-page">
        <header className="forensics-header">
          <div className="section-label">Signal inspection</div>
          <h1>Audio Forensic Inspector</h1>
          <p>Review the audio waveform, frequency content, file metadata, and signal-derived indicators alongside the detector result.</p>
        </header>

        <form onSubmit={handleInspect}>
          <div
            className={`dropzone ${isDragging ? 'active' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <div className="dropzone-icon" aria-hidden="true">♫</div>
            <h3>{audioFile ? 'Audio ready for inspection' : 'Drop an audio file to inspect'}</h3>
            <p>WAV, MP3, FLAC, M4A, WEBM, and supported video formats · up to 25 MB</p>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*,video/*"
              hidden
              onChange={(e) => {
                selectAudio(e.target.files?.[0])
                e.currentTarget.value = ''
              }}
            />
            <div className="dropzone-actions">
              <button type="button" className="btn btn-ghost" onClick={() => fileInputRef.current?.click()}>
                {audioFile ? 'Choose another file' : 'Choose audio'}
              </button>
              <button type="submit" className="btn btn-primary" disabled={!audioFile || analyzing}>
                {analyzing ? 'Analyzing audio…' : 'Run inspection'}
              </button>
            </div>
            {audioFile && <div className="file-hint">Selected: {audioFile.name}</div>}
          </div>
        </form>

        {audioFile && audioUrl && (
          <section className="forensics-card forensics-preview">
            <div className="forensics-card-heading">
              <div><div className="section-label">Selected audio</div><h2>{audioFile.name}</h2></div>
              <span className="forensics-meta-chip">{formatSize(audioFile.size)}</span>
            </div>
            <WaveformPlayer data={spectrogram} audioUrl={audioUrl} />
          </section>
        )}

        {error && <div className="alert error" role="alert">{error}</div>}

        {result && (
          <div className="forensics-results">
            {result.prediction_mode === 'placeholder' && (
              <div className="alert warning" role="status">
                The anti-deepfake model weights are not installed. The verdict and confidence below are placeholder output, not an actual model prediction. Signal visualizations and measurements are still computed from this audio.
              </div>
            )}
            {result.prediction_mode === 'experimental_ensemble' && (
              <div className="alert warning" role="status">
                This experimental result combines the Wav2Vec2 classifier with hand-built signal heuristics. The additional model comparison values are estimates, not independent trained-model predictions.
              </div>
            )}

            <section className="forensics-card">
              <div className="forensics-card-heading">
                <div><div className="section-label">Analysis summary</div><h2>Detection result</h2></div>
                <span className={`status-pill ${result.prediction === 'real' ? 'pill-green' : 'pill-red'}`}>
                  {result.prediction === 'real' ? 'Authentic' : 'Synthetic'}
                </span>
              </div>
              <div className="forensics-metadata">
                <div><span>Confidence</span><strong>{result.confidence ?? '—'}{result.confidence != null ? '%' : ''}</strong></div>
                <div><span>Duration</span><strong>{formatDuration(result.duration_seconds)}</strong></div>
                <div><span>Sample rate</span><strong>{result.sample_rate ? `${(result.sample_rate / 1000).toFixed(1)} kHz` : '—'}</strong></div>
                <div><span>File size</span><strong>{formatSize(audioFile?.size)}</strong></div>
                <div><span>File name</span><strong title={audioFile?.name}>{audioFile?.name || '—'}</strong></div>
                <div><span>Detection ID</span><strong>{result.id ?? '—'}</strong></div>
              </div>
              {spectrogram?.spectrogram ? (
                <div className="forensics-visualization">
                  <h3>Frequency content over time</h3>
                  <SpectrogramChart data={spectrogram} width={760} height={250} />
                  <p className="forensics-note">Mel spectrogram · {spectrogram.n_mels} frequency bands · {spectrogram.time_frames} time frames</p>
                </div>
              ) : (
                <p className="forensics-note">{spectrogramError || (analyzing ? 'Generating spectrogram…' : 'Spectrogram is not available for this record.')}</p>
              )}
            </section>

            {indicators.length > 0 && (
              <section className="forensics-card">
                <div className="section-label">Computed from this audio</div>
                <h2>Signal indicators</h2>
                <p className="forensics-note">These measurements describe acoustic properties. They are not separate classifier verdicts or proof that a clip was manipulated.</p>
                <div className="forensics-indicator-grid">
                  {indicators.map(([label, value, description, unit = '%']) => (
                    <article className="forensics-indicator" key={label}>
                      <span>{label}</span>
                      <strong>{value == null ? '—' : `${value}${unit}`}</strong>
                      <small>{description}</small>
                    </article>
                  ))}
                </div>
              </section>
            )}

            {Array.isArray(result.temporal_chunks) && result.temporal_chunks.length > 0 && (
              <section className="forensics-card">
                <div className="section-label">Local signal variation</div>
                <h2>Audio timeline</h2>
                <p className="forensics-note">Each block summarizes a short audio chunk using signal heuristics. This is not a trained segment-level spoof detector and does not confirm an edit or splice.</p>
                <div className="forensics-timeline" role="img" aria-label="Heuristic signal variation across audio chunks">
                  {result.temporal_chunks.map((chunk, index) => (
                    <span
                      key={`${chunk.start_time}-${index}`}
                      className={chunk.spoof_prob >= 50 ? 'high-variation' : 'low-variation'}
                      style={{ opacity: Math.max(0.35, Number(chunk.spoof_prob || 0) / 100) }}
                      title={`${chunk.start_time}s–${chunk.end_time}s · heuristic score ${chunk.spoof_prob}%`}
                    />
                  ))}
                </div>
                <div className="forensics-timeline-scale"><span>0:00</span><span>{formatDuration(result.duration_seconds)}</span></div>
              </section>
            )}
          </div>
        )}
      </main>
      <Footer />
    </>
  )
}
