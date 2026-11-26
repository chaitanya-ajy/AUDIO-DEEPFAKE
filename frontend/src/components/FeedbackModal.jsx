import { useState } from 'react'
import { submitFeedback } from '../api.js'

export default function FeedbackModal({ detection, onClose, onSuccess }) {
  const [isCorrect, setIsCorrect] = useState(null)
  const [correctLabel, setCorrectLabel] = useState('')
  const [comment, setComment] = useState('')
  const [agreementType, setAgreementType] = useState('rating')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    if (isCorrect === null) return
    if (!detection?.id) {
      setError('Detection ID is missing. Please refresh and try again.')
      return
    }

    setSubmitting(true)
    setError(null)

    const finalCorrectLabel = isCorrect
      ? null
      : correctLabel || (detection?.prediction === 'fake' ? 'real' : 'fake')

    try {
      await submitFeedback(detection.id, {
        isCorrect,
        correctLabel: finalCorrectLabel,
        comment: comment?.trim() || null,
        agreementType
      })
      setSuccess(true)
      setTimeout(() => {
        onSuccess && onSuccess()
        onClose()
      }, 1500)
    } catch (err) {
      setError(err.message || 'Failed to submit feedback. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  if (success) {
    return (
      <div className="modal-overlay">
        <div className="modal feedback-modal success">
          <div className="modal-success-icon">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4fe3c1" strokeWidth="2">
              <path d="M22 11.08V12a10 10 0 11-5.93-9.14" strokeLinecap="round" strokeLinejoin="round" />
              <polyline points="22 4 12 14.01 9 11.01" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <h3>Thank you!</h3>
          <p>Your feedback has been submitted successfully.</p>
          <button className="btn btn-primary" onClick={onClose}>Close</button>
        </div>
      </div>
    )
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal feedback-modal" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>

        <h3>Rate This Prediction</h3>
        <p className="modal-subtitle">
          Was the model's prediction correct? Your feedback helps us improve accuracy.
        </p>

        <div className="current-prediction">
          <span className={`verdict-badge ${detection.prediction}`}>
            {detection.prediction === 'fake' ? 'Synthetic' : 'Authentic'}
          </span>
          <span className="confidence-badge">{detection.confidence}% confidence</span>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="feedback-question">
            <label>Is this prediction correct?</label>
            <div className="feedback-buttons">
              <button
                type="button"
                className={`feedback-btn correct ${isCorrect === true ? 'selected' : ''}`}
                onClick={() => {
                  setIsCorrect(true)
                  setCorrectLabel('')
                }}
              >
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polyline points="20 6 9 17 4 12" />
                </svg>
                Yes, it's correct
              </button>
              <button
                type="button"
                className={`feedback-btn incorrect ${isCorrect === false ? 'selected' : ''}`}
                onClick={() => {
                  setIsCorrect(false)
                  if (!correctLabel) {
                    setCorrectLabel(detection?.prediction === 'fake' ? 'real' : 'fake')
                  }
                }}
              >
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
                No, it's wrong
              </button>
            </div>
          </div>

          {isCorrect === false && (
            <div className="feedback-question">
              <label>What is the correct label?</label>
              <div className="label-select">
                <button
                  type="button"
                  className={`label-btn real ${correctLabel === 'real' ? 'selected' : ''}`}
                  onClick={() => setCorrectLabel('real')}
                >
                  Authentic
                </button>
                <button
                  type="button"
                  className={`label-btn fake ${correctLabel === 'fake' ? 'selected' : ''}`}
                  onClick={() => setCorrectLabel('fake')}
                >
                  Synthetic
                </button>
              </div>
            </div>
          )}

          <div className="feedback-question">
            <label>Feedback type</label>
            <select
              value={agreementType}
              onChange={e => setAgreementType(e.target.value)}
            >
              <option value="rating">General Rating</option>
              <option value="dispute">Report Dispute</option>
              <option value="training_data">Mark for Training</option>
            </select>
          </div>

          <div className="feedback-question">
            <label>Additional comments (optional)</label>
            <textarea
              value={comment}
              onChange={e => setComment(e.target.value)}
              placeholder="Share any additional context about this prediction..."
              rows={3}
            />
          </div>

          {error && <div className="field-error">{error}</div>}

          <div className="modal-actions">
            <button type="button" className="btn btn-ghost" onClick={onClose}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={isCorrect === null || submitting}
            >
              {submitting ? 'Submitting...' : 'Submit Feedback'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}