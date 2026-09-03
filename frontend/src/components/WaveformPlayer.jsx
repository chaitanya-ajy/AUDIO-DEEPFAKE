import { useEffect, useRef, useState } from 'react'

export default function WaveformPlayer({ data, audioUrl }) {
  const canvasRef = useRef(null)
  const audioRef = useRef(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [waveformData, setWaveformData] = useState([])

  useEffect(() => {
    if (!data?.waveform || !canvasRef.current) return
    setWaveformData(data.waveform)
  }, [data])

  useEffect(() => {
    if (!waveformData.length || !canvasRef.current) return

    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    const dpr = window.devicePixelRatio || 1
    const width = canvas.offsetWidth
    const height = canvas.offsetHeight

    canvas.width = width * dpr
    canvas.height = height * dpr
    ctx.scale(dpr, dpr)

    const barWidth = width / waveformData.length
    const centerY = height / 2

    ctx.fillStyle = '#4fe3c1'

    waveformData.forEach((value, index) => {
      const barHeight = value * height * 0.8
      const x = index * barWidth
      const y = centerY - barHeight / 2
      ctx.fillRect(x, y, barWidth - 1, barHeight)
    })
  }, [waveformData])

  function handleTimeUpdate() {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime)
    }
  }

  function handleLoadedMetadata() {
    if (audioRef.current) {
      setDuration(audioRef.current.duration)
    }
  }

  function togglePlay() {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause()
      } else {
        audioRef.current.play()
      }
      setIsPlaying(!isPlaying)
    }
  }

  function handleSeek(e) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    const percent = x / rect.width
    if (audioRef.current) {
      audioRef.current.currentTime = percent * duration
    }
  }

  function formatTime(seconds) {
    if (!seconds || isNaN(seconds)) return '0:00'
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const progress = duration > 0 ? (currentTime / duration) * 100 : 0

  return (
    <div className="waveform-player">
      {audioUrl && (
        <audio
          ref={audioRef}
          src={audioUrl}
          onTimeUpdate={handleTimeUpdate}
          onLoadedMetadata={handleLoadedMetadata}
          onEnded={() => setIsPlaying(false)}
        />
      )}

      <div className="waveform-container" onClick={handleSeek}>
        <canvas ref={canvasRef} className="waveform-canvas" />
        <div
          className="waveform-progress"
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="waveform-controls">
        <button
          className="play-button"
          onClick={togglePlay}
          disabled={!audioUrl}
        >
          {isPlaying ? (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="4" width="4" height="16" />
              <rect x="14" y="4" width="4" height="16" />
            </svg>
          ) : (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5,3 19,12 5,21" />
            </svg>
          )}
        </button>

        <span className="time-display">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
      </div>
    </div>
  )
}