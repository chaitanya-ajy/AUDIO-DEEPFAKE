import { useState } from 'react'
import { createShare } from '../api.js'

export default function ShareModal({ detection, onClose }) {
  const [title, setTitle] = useState('')
  const [includeAudio, setIncludeAudio] = useState(false)
  const [expiresDays, setExpiresDays] = useState(30)
  const [creating, setCreating] = useState(false)
  const [shareUrl, setShareUrl] = useState(null)
  const [error, setError] = useState(null)
  const [copied, setCopied] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setCreating(true)
    setError(null)

    try {
      const data = await createShare(detection.id, {
        title: title || null,
        isPublic: true,
        includeAudio,
        expiresDays
      })
      setShareUrl(`${window.location.origin}/shared/${data.share_id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setCreating(false)
    }
  }

  function copyToClipboard() {
    if (shareUrl) {
      navigator.clipboard.writeText(shareUrl)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal share-modal" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>

        <h3>Share Detection</h3>
        <p className="modal-subtitle">
          Create a public link to share this detection result with others.
        </p>

        {shareUrl ? (
          <div className="share-result">
            <div className="success-icon-share">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4fe3c1" strokeWidth="2">
                <circle cx="18" cy="5" r="3" />
                <circle cx="6" cy="12" r="3" />
                <circle cx="18" cy="19" r="3" />
                <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
                <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
              </svg>
            </div>
            <p>Your shareable link is ready:</p>
            <div className="share-link-box">
              <input
                type="text"
                value={shareUrl}
                readOnly
                className="share-link-input"
                onClick={e => e.target.select()}
              />
              <button
                className="btn btn-primary"
                onClick={copyToClipboard}
              >
                {copied ? 'Copied!' : 'Copy'}
              </button>
            </div>
            <p className="share-note">
              This link will expire in {expiresDays} days.
            </p>
            <button className="btn btn-ghost btn-block" onClick={onClose}>
              Close
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>Title (optional)</label>
              <input
                type="text"
                value={title}
                onChange={e => setTitle(e.target.value)}
                placeholder="e.g., Suspicious call recording"
              />
            </div>

            <div className="form-group">
              <label>Expires in</label>
              <select
                value={expiresDays}
                onChange={e => setExpiresDays(Number(e.target.value))}
              >
                <option value={1}>1 day</option>
                <option value={7}>7 days</option>
                <option value={30}>30 days</option>
                <option value={90}>90 days</option>
                <option value={0}>Never</option>
              </select>
            </div>

            <div className="form-group checkbox-group">
              <label>
                <input
                  type="checkbox"
                  checked={includeAudio}
                  onChange={e => setIncludeAudio(e.target.checked)}
                />
                Include original audio file in share
              </label>
              <p className="help-text">
                By default, only the prediction and metadata are shared.
              </p>
            </div>

            {error && <div className="field-error">{error}</div>}

            <div className="modal-actions">
              <button type="button" className="btn btn-ghost" onClick={onClose}>
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={creating}
              >
                {creating ? 'Creating...' : 'Create Share Link'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}