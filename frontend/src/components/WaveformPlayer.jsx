import { useEffect, useRef, useState } from 'react'

export default function WaveformPlayer({ data, audioUrl }) {
  const canvasRef = useRef(null)
  const audioRef = useRef(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [waveformData, setWaveformData] = useState([])

  useEffect(() => {
    let cancelled = false
    let audioContext
    setCurrentTime(0)
    setDuration(0)
    setIsPlaying(false)

    if (Array.isArray(data?.waveform) && data.waveform.length) {
      setWaveformData(data.waveform)
      return undefined
    }
    setWaveformData([])
    if (!audioUrl) {
      setWaveformData([])
      return undefined
    }

    async function extractWaveform() {
      try {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext
        if (!AudioContextClass) return
        const response = await fetch(audioUrl)
        if (!response.ok) throw new Error('Could not load audio preview')
        const audioBytes = await response.arrayBuffer()
        audioContext = new AudioContextClass()
        const decoded = await audioContext.decodeAudioData(audioBytes)
        if (cancelled) return

        const channel = decoded.getChannelData(0)
        const samplesPerBar = Math.max(1, Math.ceil(channel.length / 320))
        const peaks = []
        let maximum = 0
        for (let start = 0; start < channel.length; start += samplesPerBar) {
          let peak = 0
          const end = Math.min(channel.length, start + samplesPerBar)
          for (let i = start; i < end; i += 1) peak = Math.max(peak, Math.abs(channel[i]))
          peaks.push(peak)
          maximum = Math.max(maximum, peak)
        }
        setWaveformData(maximum ? peaks.map((peak) => peak / maximum) : peaks)
      } catch {
        if (!cancelled) setWaveformData([])
      }
    }

    extractWaveform()
    return () => {
      cancelled = true
      if (audioContext && audioContext.state !== 'closed') audioContext.close().catch(() => {})
    }
  }, [audioUrl, data])

  useEffect(() => {
    if (!waveformData.length || !canvasRef.current) return

    const canvas = canvasRef.current
    const dpr = window.devicePixelRatio || 1
    function drawWaveform() {
      const width = canvas.clientWidth
      const height = canvas.clientHeight
      if (!width || !height) return
      canvas.width = width * dpr
      canvas.height = height * dpr
      const ctx = canvas.getContext('2d')
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.clearRect(0, 0, width, height)
      const barWidth = width / waveformData.length
      const centerY = height / 2
      ctx.fillStyle = '#4fe3c1'
      waveformData.forEach((value, index) => {
        const barHeight = Math.max(2, value * height * 0.82)
        ctx.fillRect(index * barWidth, centerY - barHeight / 2, Math.max(1, barWidth - 1), barHeight)
      })
    }
    drawWaveform()
    const observer = new ResizeObserver(drawWaveform)
    observer.observe(canvas)
    return () => observer.disconnect()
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
