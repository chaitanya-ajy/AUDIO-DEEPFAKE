import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import { fetchHistory, isLoggedIn } from '../api.js'

export default function History() {
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!isLoggedIn()) {
      navigate('/login')
      return
    }
    loadHistory()
  }, [])

  async function loadHistory() {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchHistory()
      setItems(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Failed to load detection history.')
    } finally {
      setLoading(false)
    }
  }

  function formatDuration(seconds) {
    if (seconds == null) return '—'
    const m = Math.floor(seconds / 60)
    const s = Math.round(seconds % 60)
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }

  return (
    <>
      <Navbar />
      <div className="dashboard-shell">
        <div className="container">
          <div className="dashboard-header">
            <div>
              <div className="section-label">Records</div>
              <h1>Detection History</h1>
            </div>
            <div className="dashboard-actions">
              <Link to="/detect" className="btn btn-primary">
                Analyze New Audio
              </Link>
              <Link to="/dashboard" className="btn btn-ghost">
                Back to Dashboard
              </Link>
            </div>
          </div>

          {loading ? (
            <div className="loading-state">
              <div className="spinner" />
              <p>Loading detection history...</p>
            </div>
          ) : error ? (
            <div className="error-state">
              <p>{error}</p>
              <button type="button" className="btn btn-primary" onClick={loadHistory}>
                Try Again
              </button>
            </div>
          ) : items.length === 0 ? (
            <div className="dashboard-section" style={{ textAlign: 'center' }}>
              <h2>No detections yet</h2>
              <p style={{ marginBottom: 20 }}>
                Analyze an audio clip while logged in to see your saved detections here.
              </p>
              <Link to="/detect" className="btn btn-primary">
                Start Detection
              </Link>
            </div>
          ) : (
            <div className="dashboard-section" style={{ padding: 0, overflow: 'hidden' }}>
              <div className="table-responsive">
                <table className="benchmark-table">
                  <thead>
                    <tr>
                      <th>File Name</th>
                      <th>Verdict</th>
                      <th>Confidence</th>
                      <th>Duration</th>
                      <th>Analyzed</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((item) => (
                      <tr key={item.id}>
                        <td><strong>{item.file_name}</strong></td>
                        <td>
                          <span className={`status-pill ${item.prediction === 'real' ? 'pill-green' : 'pill-red'}`}>
                            {item.prediction === 'real' ? 'Authentic' : 'Synthetic'}
                          </span>
                        </td>
                        <td><strong>{item.confidence}%</strong></td>
                        <td>{formatDuration(item.duration_seconds)}</td>
                        <td>{item.created_at ? new Date(item.created_at).toLocaleString() : '—'}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-ghost"
                            onClick={() => navigate('/result', { state: { result: item, fileName: item.file_name } })}
                          >
                            View Report
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
      <Footer />
    </>
  )
}
