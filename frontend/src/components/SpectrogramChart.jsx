import { useEffect, useRef, useState } from 'react'

export default function SpectrogramChart({ data, width = 600, height = 200 }) {
  const canvasRef = useRef(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!data?.spectrogram || !canvasRef.current) return

    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    const dpr = window.devicePixelRatio || 1

    canvas.width = width * dpr
    canvas.height = height * dpr
    canvas.style.width = `${width}px`
    canvas.style.height = `${height}px`
    ctx.scale(dpr, dpr)

    const spectrogram = data.spectrogram
    const rows = spectrogram.length
    const cols = spectrogram[0]?.length || 0

    if (rows === 0 || cols === 0) {
      setError('No spectrogram data available')
      return
    }

    const cellWidth = width / cols
    const cellHeight = height / rows

    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const value = spectrogram[y][x]
        const color = getHeatmapColor(value)
        ctx.fillStyle = color
        ctx.fillRect(x * cellWidth, y * cellHeight, cellWidth + 1, cellHeight + 1)
      }
    }

    // Draw time axis
    ctx.fillStyle = '#8b98a1'
    ctx.font = '10px JetBrains Mono, monospace'
    ctx.fillText('0s', 5, height - 5)
    ctx.fillText(`${data.duration_seconds?.toFixed(1) || 0}s`, width - 40, height - 5)

    // Draw frequency axis labels
    ctx.fillText('Low', 5, 15)
    ctx.fillText('High', 5, height - 20)
  }, [data, width, height])

  function getHeatmapColor(value) {
    // Normalize value to 0-1 range
    const v = Math.max(0, Math.min(1, value))

    // Custom heatmap colors (blue to red)
    if (v < 0.25) {
      return `rgb(${Math.round(0)}, ${Math.round(v * 4 * 100)}, ${Math.round(255)})`
    } else if (v < 0.5) {
      const t = (v - 0.25) * 4
      return `rgb(${Math.round(t * 255)}, ${Math.round(100 + t * 100)}, ${Math.round(255 - t * 255)})`
    } else if (v < 0.75) {
      const t = (v - 0.5) * 4
      return `rgb(${Math.round(255)}, ${Math.round(200 - t * 155)}, ${Math.round(0)})`
    } else {
      const t = (v - 0.75) * 4
      return `rgb(${Math.round(255)}, ${Math.round(45 + t * 210)}, ${Math.round(0)})`
    }
  }

  if (error) {
    return (
      <div className="spectrogram-error">
        <p>{error}</p>
      </div>
    )
  }

  return (
    <div className="spectrogram-container">
      <canvas
        ref={canvasRef}
        className="spectrogram-canvas"
        width={width}
        height={height}
      />
      <div className="spectrogram-legend">
        <span>Low</span>
        <div className="legend-gradient" />
        <span>High</span>
      </div>
    </div>
  )
}