/**
 * API Service Contract - Nơi DUY NHẤT gọi REST API sang FastAPI Backend.
 */
const API_BASE = '/api/v1'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options)
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try {
      const err = await res.json()
      detail = err.detail || JSON.stringify(err)
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  return res.json()
}

export const api = {
  // Meetings
  listMeetings: () => request('/meetings'),
  getMeeting: (id) => request(`/meetings/${id}`),
  uploadMeeting: (formData) => request('/meetings/upload', { method: 'POST', body: formData }),
  updateMeeting: (id, payload) =>
    request(`/meetings/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  renameSpeaker: (id, old_name, new_name) =>
    request(`/meetings/${id}/rename-speaker`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ old_name, new_name }),
    }),
  resummarizeMeeting: (id) => request(`/meetings/${id}/resummarize`, { method: 'POST' }),
  deleteMeeting: (id) => request(`/meetings/${id}`, { method: 'DELETE' }),
  getDocxExportUrl: (id, includeTranscript = true) =>
    `${API_BASE}/export/${id}/docx?include_transcript=${includeTranscript}`,

  // Dictionaries
  listDictionaries: () => request('/dictionaries'),
  createDictionary: (payload) =>
    request('/dictionaries', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadDictionaryFile: (formData) => request('/dictionaries/upload', { method: 'POST', body: formData }),
  deleteDictionary: (id) => request(`/dictionaries/${id}`, { method: 'DELETE' }),

  // Voiceprints
  listVoiceprints: () => request('/voiceprints'),
  registerVoiceprint: (formData) => request('/voiceprints', { method: 'POST', body: formData }),
  deleteVoiceprint: (id) => request(`/voiceprints/${id}`, { method: 'DELETE' }),

  // AI Settings & Failover Pool
  getAISettings: () => request('/ai-settings'),
  updateAISettings: (payload) =>
    request('/ai-settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  testAIFailover: () => request('/ai-settings/test-failover', { method: 'POST' }),
}
