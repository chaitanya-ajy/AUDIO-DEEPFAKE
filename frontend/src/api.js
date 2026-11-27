const API_URL = import.meta.env.VITE_API_URL || ''

function getToken() {
  return localStorage.getItem('token')
}

function notifyAuthChanged() {
  window.dispatchEvent(new Event('authchange'))
}

function saveToken(token) {
  localStorage.setItem('token', token)
  notifyAuthChanged()
}

function authHeaders() {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

function extractErrorMessage(data) {
  if (!data || typeof data !== 'object') return ''
  if (typeof data.detail === 'string') return data.detail
  if (Array.isArray(data.detail)) {
    return data.detail.map((d) => d.msg || d.message || JSON.stringify(d)).join(', ')
  }
  if (data.detail && typeof data.detail === 'object') {
    if (data.detail.error) return data.detail.error
    if (data.detail.errors?.form) return data.detail.errors.form
    if (data.detail.errors && typeof data.detail.errors === 'object') {
      return Object.values(data.detail.errors)[0] || ''
    }
  }
  if (data.error) return data.error
  if (data.errors?.form) return data.errors.form
  if (data.errors && typeof data.errors === 'object') {
    return Object.values(data.errors)[0] || ''
  }
  if (data.message) return data.message
  return ''
}

async function parseResponse(res, { clearAuthOn401 = true } = {}) {
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    // A token signed by a previous backend configuration cannot be recovered
    // client-side. Clear it so the UI does not continue to show a stale session.
    if (res.status === 401 && clearAuthOn401) {
      logout()
      throw new Error('Your session has expired or is no longer valid. Please log in again.')
    }

    const message = extractErrorMessage(data)
    throw new Error(message || 'Something went wrong. Please try again.')
  }
  return data
}

export async function registerUser({ name, email, password }) {
  const res = await fetch(`${API_URL}/api/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, email, password }),
  })
  const data = await parseResponse(res)
  if (data.token) saveToken(data.token)
  return data
}

export async function loginUser({ email, password }) {
  const res = await fetch(`${API_URL}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  const data = await parseResponse(res, { clearAuthOn401: false })
  if (data.token) saveToken(data.token)
  return data
}

export function logout() {
  localStorage.removeItem('token')
  notifyAuthChanged()
}

export function isLoggedIn() {
  const token = getToken()
  if (!token) return false

  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    return !payload.exp || payload.exp * 1000 > Date.now()
  } catch {
    // This is a UI convenience check only; the backend remains authoritative.
    logout()
    return false
  }
}

export async function analyzeAudio(file) {
  const formData = new FormData()
  formData.append('file', file)

  const res = await fetch(`${API_URL}/api/detect`, {
    method: 'POST',
    headers: { ...authHeaders() },
    body: formData,
  })
  return parseResponse(res)
}

export async function fetchHistory() {
  const res = await fetch(`${API_URL}/api/history`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function downloadDetectionReport(detectionId) {
  const res = await fetch(`${API_URL}/api/reports/detections/${detectionId}.pdf`, {
    headers: { ...authHeaders() },
  })
  if (!res.ok) await parseResponse(res)

  const blob = await res.blob()
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = `TRUEVOICE-detection-${detectionId}.pdf`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
}

// New API functions for enhanced features

export async function getAnalyticsOverview(days = 30) {
  const res = await fetch(`${API_URL}/api/analytics/overview?days=${days}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getAnalyticsDetections(days = 30, limit = 100, offset = 0, prediction = null) {
  let url = `${API_URL}/api/analytics/detections?days=${days}&limit=${limit}&offset=${offset}`
  if (prediction) url += `&prediction=${prediction}`
  const res = await fetch(url, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getAnalyticsStatsSummary() {
  const res = await fetch(`${API_URL}/api/analytics/stats/summary`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getAnalyticsConfidenceDistribution(bins = 10) {
  const res = await fetch(`${API_URL}/api/analytics/confidence-distribution?bins=${bins}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getTeamStats() {
  const res = await fetch(`${API_URL}/api/analytics/team/stats`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function submitFeedback(detectionId, data) {
  const res = await fetch(`${API_URL}/api/feedback/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({
      detection_id: Number(detectionId),
      is_correct: Boolean(data.isCorrect),
      correct_label: data.correctLabel || null,
      comment: data.comment || null,
      agreement_type: data.agreementType || 'rating'
    }),
  })
  return parseResponse(res)
}

export async function getFeedbackForDetection(detectionId) {
  const res = await fetch(`${API_URL}/api/feedback/detection/${detectionId}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getUserFeedback(limit = 50, offset = 0) {
  let url = `${API_URL}/api/feedback/user?limit=${limit}&offset=${offset}`
  const res = await fetch(url, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getFeedbackStats() {
  const res = await fetch(`${API_URL}/api/feedback/stats`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function createDispute(detectionId, data) {
  const res = await fetch(`${API_URL}/api/disputes/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({
      detection_id: detectionId,
      reason: data.reason,
      description: data.description,
      suggested_label: data.suggestedLabel,
      evidence_url: data.evidenceUrl
    }),
  })
  return parseResponse(res)
}

export async function listDisputes(status = null, limit = 50, offset = 0) {
  let url = `${API_URL}/api/disputes/?limit=${limit}&offset=${offset}`
  if (status) url += `&status=${status}`
  const res = await fetch(url, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getDispute(disputeId) {
  const res = await fetch(`${API_URL}/api/disputes/${disputeId}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function reviewDispute(disputeId, data) {
  const res = await fetch(`${API_URL}/api/disputes/${disputeId}/review`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({
      status: data.status,
      review_notes: data.reviewNotes
    }),
  })
  return parseResponse(res)
}

export async function createShare(detectionId, data) {
  const res = await fetch(`${API_URL}/api/shares/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({
      detection_id: detectionId,
      title: data.title,
      is_public: data.isPublic,
      include_audio: data.includeAudio,
      expires_days: data.expiresDays
    }),
  })
  return parseResponse(res)
}

export async function listShares(isActive = null, limit = 50, offset = 0) {
  let url = `${API_URL}/api/shares/?limit=${limit}&offset=${offset}`
  if (isActive !== null) url += `&is_active=${isActive}`
  const res = await fetch(url, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function deleteShare(shareId) {
  const res = await fetch(`${API_URL}/api/shares/${shareId}`, {
    method: 'DELETE',
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function testAPIKey(keyId) {
  const res = await fetch(`${API_URL}/api/api-keys/${keyId}/test`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function createTeam(data) {
  const res = await fetch(`${API_URL}/api/teams/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify(data),
  })
  return parseResponse(res)
}

export async function getTeam(teamId, includeMembers = false) {
  const res = await fetch(`${API_URL}/api/teams/${teamId}?include_members=${includeMembers}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function updateTeam(teamId, data) {
  const res = await fetch(`${API_URL}/api/teams/${teamId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify(data),
  })
  return parseResponse(res)
}

export async function deleteTeam(teamId) {
  const res = await fetch(`${API_URL}/api/teams/${teamId}`, {
    method: 'DELETE',
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function listTeamMembers(teamId) {
  const res = await fetch(`${API_URL}/api/teams/${teamId}/members`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function inviteMember(teamId, data) {
  const res = await fetch(`${API_URL}/api/teams/${teamId}/invite`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify(data),
  })
  return parseResponse(res)
}

export async function getProfile() {
  const res = await fetch(`${API_URL}/api/settings/me`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function updateProfile(data) {
  const res = await fetch(`${API_URL}/api/settings/me`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify(data),
  })
  return parseResponse(res)
}

export async function changePassword(data) {
  const res = await fetch(`${API_URL}/api/settings/password`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify(data),
  })
  return parseResponse(res)
}

export async function verifyEmail(token) {
  const res = await fetch(`${API_URL}/api/settings/verify-email`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({ token }),
  })
  return parseResponse(res)
}

export async function resendVerificationEmail(email) {
  const res = await fetch(`${API_URL}/api/settings/resend-verification`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({ email }),
  })
  return parseResponse(res)
}

export async function forgotPassword(email) {
  const res = await fetch(`${API_URL}/api/settings/forgot-password`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({ email }),
  })
  return parseResponse(res)
}

export async function resetPassword(token, newPassword) {
  const res = await fetch(`${API_URL}/api/settings/reset-password`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({ token, new_password: newPassword }),
  })
  return parseResponse(res)
}

export async function deleteAccount(password) {
  const res = await fetch(`${API_URL}/api/settings/me`, {
    method: 'DELETE',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders()
    },
    body: JSON.stringify({ password }),
  })
  return parseResponse(res)
}

export async function getSpectrogram(detectionId) {
  const res = await fetch(`${API_URL}/api/spectrogram/${detectionId}`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function regenerateSpectrogram(detectionId) {
  const res = await fetch(`${API_URL}/api/spectrogram/regenerate/${detectionId}`, {
    method: 'POST',
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

// ==========================================
// Capstone Benchmarking & Forensics APIs (O2, O3, O5)
// ==========================================

export async function getBenchmarkModels() {
  const res = await fetch(`${API_URL}/api/benchmark/models`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getBenchmarkGeneralisation() {
  const res = await fetch(`${API_URL}/api/benchmark/generalisation`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function getBenchmarkBoundaryStress() {
  const res = await fetch(`${API_URL}/api/benchmark/boundary-stress`, {
    headers: { ...authHeaders() },
  })
  return parseResponse(res)
}

export async function evaluateAudioAcrossModels(file) {
  const formData = new FormData()
  formData.append('file', file)

  const res = await fetch(`${API_URL}/api/benchmark/evaluate-audio`, {
    method: 'POST',
    headers: { ...authHeaders() },
    body: formData,
  })
  return parseResponse(res)
}

export async function computeCustomMetrics(bonafideScores, spoofScores, pSpoof = 0.05, pTar = 0.95) {
  const res = await fetch(`${API_URL}/api/benchmark/compute-metrics`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
    },
    body: JSON.stringify({
      bonafide_scores: bonafideScores,
      spoof_scores: spoofScores,
      p_spoof: pSpoof,
      p_tar: pTar,
    }),
  })
  return parseResponse(res)
}
