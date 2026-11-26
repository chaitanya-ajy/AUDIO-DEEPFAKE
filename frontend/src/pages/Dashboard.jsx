import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'
import {
  downloadDetectionReport,
  fetchHistory,
  getAnalyticsOverview,
  getAnalyticsStatsSummary,
  isLoggedIn,
} from '../api.js'

export default function Dashboard() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [overview, setOverview] = useState(null)
  const [stats, setStats] = useState(null)
  const [recentItems, setRecentItems] = useState([])
  const [error, setError] = useState(null)
  const [reportError, setReportError] = useState('')
  const [reportLoadingId, setReportLoadingId] = useState(null)
  const [period, setPeriod] = useState(30)

  useEffect(() => {
    if (!isLoggedIn()) {
      navigate('/login')
      return
    }
    loadData()
  }, [period])

  async function loadData() {
    setLoading(true)
    setError(null)
    try {
      const [overviewData, statsData, historyData] = await Promise.all([
        getAnalyticsOverview(period),
        getAnalyticsStatsSummary(),
        fetchHistory(),
      ])
      setOverview(overviewData)
      setStats(statsData)
      setRecentItems(Array.isArray(historyData) ? historyData.slice(0, 5) : [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleDownloadReport(detectionId) {
    setReportError('')
    setReportLoadingId(detectionId)
    try {
      await downloadDetectionReport(detectionId)
    } catch (err) {
      setReportError(err.message || 'Could not download this report.')
    } finally {
      setReportLoadingId(null)
    }
  }

  function formatDate(dateStr) {
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric'
    })
  }

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="dashboard-shell">
          <div className="container">
            <div className="loading-state">
              <div className="spinner" />
              <p>Loading analytics...</p>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  if (error) {
    return (
      <>
        <Navbar />
        <div className="dashboard-shell">
          <div className="container">
            <div className="error-state">
              <p>{error}</p>
              <button className="btn btn-primary" onClick={loadData}>
                Try Again
              </button>
            </div>
          </div>
        </div>
        <Footer />
      </>
    )
  }

  return (
    <>
      <Navbar />

      <div className="dashboard-shell">
        <div className="container">
          <div className="dashboard-header">
            <div>
              <div className="section-label">Analytics</div>
              <h1>Dashboard</h1>
            </div>
            <div className="period-selector">
              <button
                className={`period-btn ${period === 7 ? 'active' : ''}`}
                onClick={() => setPeriod(7)}
              >
                7 days
              </button>
              <button
                className={`period-btn ${period === 30 ? 'active' : ''}`}
                onClick={() => setPeriod(30)}
              >
                30 days
              </button>
              <button
                className={`period-btn ${period === 90 ? 'active' : ''}`}
                onClick={() => setPeriod(90)}
              >
                90 days
              </button>
            </div>
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 20V10M18 20V4M6 20v-4" strokeLinecap="round" />
                </svg>
              </div>
              <div className="stat-value">{stats?.total_detections_all_time ?? overview?.total_analyzed ?? 0}</div>
              <div className="stat-label">Files Analyzed</div>
              <div className="stat-sub">All time · {overview?.total_analyzed || 0} in last {period} days</div>
            </div>

            <div className="stat-card">
              <div className="stat-icon real">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polyline points="20 6 9 17 4 12" />
                </svg>
              </div>
              <div className="stat-value real">{overview?.real_count || 0}</div>
              <div className="stat-label">Authentic</div>
              <div className="stat-sub">
                {overview?.total_analyzed > 0
                  ? `${Math.round(overview.real_count / overview.total_analyzed * 100)}%`
                  : '0%'} of total
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon fake">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="12" cy="12" r="10" />
                  <line x1="15" y1="9" x2="9" y2="15" />
                  <line x1="9" y1="9" x2="15" y2="15" />
                </svg>
              </div>
              <div className="stat-value fake">{overview?.fake_count || 0}</div>
              <div className="stat-label">Synthetic</div>
              <div className="stat-sub">
                {overview?.total_analyzed > 0
                  ? `${Math.round(overview.fake_count / overview.total_analyzed * 100)}%`
                  : '0%'} of total
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
                </svg>
              </div>
              <div className="stat-value">{overview?.average_confidence || 0}%</div>
              <div className="stat-label">Avg. Confidence</div>
              <div className="stat-sub">Across all predictions</div>
            </div>
          </div>

          <div className="dashboard-section">
            <h2>Detection Trend</h2>
            <div className="trend-chart">
              {overview?.time_series?.length > 0 ? (
                <div className="bar-chart">
                  {overview.time_series.slice(-14).map((day, index) => {
                    const maxTotal = Math.max(1, ...overview.time_series.map(d => d.real + d.fake))
                    const dayTotal = (day.real + day.fake) || 1
                    return (
                    <div key={index} className="bar-container">
                      <div
                        className="bar"
                        style={{
                          height: `${Math.max(
                            (day.real + day.fake) / maxTotal * 100,
                            5
                          )}%`
                        }}
                        title={`${formatDate(day.date)}: ${day.real} real, ${day.fake} synthetic`}
                      >
                        <div className="bar-segments">
                          <div
                            className="bar-segment real"
                            style={{ height: `${(day.real / dayTotal) * 100}%` }}
                          />
                          <div
                            className="bar-segment fake"
                            style={{ height: `${(day.fake / dayTotal) * 100}%` }}
                          />
                        </div>
                      </div>
                      <span className="bar-label">{formatDate(day.date)}</span>
                    </div>
                    )
                  })}
                </div>
              ) : (
                <div className="empty-chart">
                  <p>No data available for this period</p>
                </div>
              )}
            </div>
            <div className="chart-legend">
              <span className="legend-item">
                <span className="legend-dot real" />
                Authentic
              </span>
              <span className="legend-item">
                <span className="legend-dot fake" />
                Synthetic
              </span>
            </div>
          </div>

          <div className="dashboard-actions">
            <Link to="/detect" className="btn btn-primary">
              Analyze New Audio
            </Link>
            <Link to="/history" className="btn btn-ghost">
              View History
            </Link>
          </div>

          <section className="dashboard-section recent-detections">
            <div className="recent-detections-heading">
              <div>
                <h2>Recent detection history</h2>
                <p>Your latest saved analyses.</p>
              </div>
              <Link to="/history" className="btn btn-ghost">View all</Link>
            </div>
            {reportError && <div className="alert error" role="alert">{reportError}</div>}
            {recentItems.length === 0 ? (
              <div className="empty-chart"><p>No saved detections yet.</p></div>
            ) : (
              <div className="table-responsive">
                <table className="benchmark-table">
                  <thead><tr><th>File</th><th>Verdict</th><th>Confidence</th><th>Analyzed</th><th>Reports</th></tr></thead>
                  <tbody>
                    {recentItems.map((item) => (
                      <tr key={item.id}>
                        <td><strong>{item.file_name}</strong></td>
                        <td><span className={`status-pill ${item.prediction === 'real' ? 'pill-green' : 'pill-red'}`}>{item.prediction === 'real' ? 'Authentic' : 'Synthetic'}</span></td>
                        <td>{item.confidence}%</td>
                        <td>{item.created_at ? new Date(item.created_at).toLocaleDateString() : '—'}</td>
                        <td>
                          <div className="recent-report-actions">
                            <button type="button" className="btn btn-ghost" onClick={() => navigate('/result', { state: { result: item, fileName: item.file_name } })}>View</button>
                            <button type="button" className="btn btn-ghost" disabled={reportLoadingId === item.id} onClick={() => handleDownloadReport(item.id)}>
                              {reportLoadingId === item.id ? 'Preparing…' : 'PDF'}
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      </div>

      <Footer />
    </>
  )
}
