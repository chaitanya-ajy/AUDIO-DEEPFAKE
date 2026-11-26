import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import WaveformPlayer from '../components/WaveformPlayer.jsx'
import { analyzeAudio } from '../api.js'

export default function Detect() {
  const navigate = useNavigate()
  const fileInputRef = useRef(null)
  const recorderRef = useRef(null)
  const mediaStreamRef = useRef(null)
  const recordedChunksRef = useRef([])

  const [file, setFile] = useState(null)
  const [audioUrl, setAudioUrl] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [error, setError] = useState('')

  function loadFile(selected) {
    if (!selected) return
    setFile(selected)
    setAudioUrl(URL.createObjectURL(selected))
    setError('')
  }

  function handleBrowse(e) {
    loadFile(e.target.files?.[0])
    e.currentTarget.value = ''
  }

  function handleDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    loadFile(e.dataTransfer.files?.[0])
  }

  function handleRemove() {
    setFile(null)
    setAudioUrl(null)
  }

  async function startRecording() {
    if (!navigator.mediaDevices || !window.MediaRecorder) {
      setError('Your browser does not support audio recording.')
      return
    }

    setError('')

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      recordedChunksRef.current = []

      const recorder = new MediaRecorder(stream)
      recorderRef.current = recorder

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          recordedChunksRef.current.push(event.data)
        }
      }

      recorder.onstop = () => {
        const blob = new Blob(recordedChunksRef.current, { type: 'audio/webm' })
        const recordedFile = new File([blob], `recording-${Date.now()}.webm`, {
          type: 'audio/webm',
        })
        loadFile(recordedFile)
        recordedChunksRef.current = []
        if (mediaStreamRef.current) {
          mediaStreamRef.current.getTracks().forEach((track) => track.stop())
          mediaStreamRef.current = null
        }
        handleAnalyze(recordedFile)
      }

      recorder.start()
      setIsRecording(true)
    } catch (err) {
      setError('Microphone access is required to record audio.')
      setIsRecording(false)
    }
  }

  function stopRecording() {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop()
      recorderRef.current = null
    }
    setIsRecording(false)
  }

  function toggleRecording() {
    if (isRecording) {
      stopRecording()
    } else {
      startRecording()
    }
  }

  async function handleAnalyze(analysisFile = file) {
    const targetFile = analysisFile instanceof File ? analysisFile : file
    if (!targetFile) return
    setError('')
    setIsAnalyzing(true)
    try {
      const result = await analyzeAudio(targetFile)
      // The result page owns its preview URL; the detector revokes its own on unmount.
      const previewUrl = URL.createObjectURL(targetFile)
      navigate('/result', { state: { result, fileName: targetFile.name, audioUrl: previewUrl } })
    } catch (err) {
      setError(err.message || 'Analysis failed. Please try again.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  function formatSize(bytes) {
    if (!bytes) return ''
    const kb = bytes / 1024
    return kb > 1024 ? `${(kb / 1024).toFixed(1)} MB` : `${kb.toFixed(0)} KB`
  }

  useEffect(() => {
    return () => {
      if (recorderRef.current && recorderRef.current.state !== 'inactive') {
        recorderRef.current.stop()
      }
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop())
      }
    }
  }, [])

  useEffect(() => () => {
    if (audioUrl) URL.revokeObjectURL(audioUrl)
  }, [audioUrl])

  return (
    <>
      <Navbar />

      <div className="detect-shell">
        <div className="container">
          <div className="detect-head">
            <div className="section-label">Detection</div>
            <h1>Upload a clip to analyze</h1>
            <p>Drag a file in, browse from your device, or record a short sample.</p>
          </div>

          <div
            className={`dropzone ${isDragging ? 'active' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            <div className="dropzone-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M12 16V4M12 4l-4 4M12 4l4 4" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <h3>Drag and drop your media file here</h3>
            <p>Supports Audio and Video formats (MP4, WEBM, WAV, MP3, etc.) — up to 25MB</p>

            <div className="dropzone-actions">
              <button type="button" className="btn btn-primary" onClick={() => fileInputRef.current?.click()}>
                Upload audio file
              </button>
              <button type="button" className="btn btn-ghost" onClick={toggleRecording}>
                {isRecording ? 'Stop recording' : 'Record audio'}
              </button>
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*,video/*"
              hidden
              onChange={handleBrowse}
            />
            <div className="file-hint">Optional: recording uses your browser's microphone access.</div>
          </div>

          {isRecording && (
            <div className="record-row">
              <span className="record-dot live"></span>
              <span className="mono" style={{ fontSize: 13.5 }}>Recording… tap "Stop recording" when you're done.</span>
            </div>
          )}

          {file && audioUrl && (
            <div className="player-card">
              <div className="player-top">
                <div>
                  <div className="player-name mono">{file.name}</div>
                  <div className="player-size mono">{formatSize(file.size)}</div>
                </div>
                <button type="button" className="remove-file" onClick={handleRemove}>Remove</button>
              </div>
              <WaveformPlayer data={null} audioUrl={audioUrl} />
            </div>
          )}

          {error && <div className="field-error" style={{ marginTop: 16 }}>{error}</div>}

          <div className="analyze-row">
            <button
              type="button"
              className="btn btn-primary"
              disabled={!file || isAnalyzing}
              onClick={() => handleAnalyze(file)}
            >
              {isAnalyzing ? 'Analyzing…' : 'Analyze'}
            </button>
          </div>
        </div>
      </div>

      <Footer />
    </>
  )
}
