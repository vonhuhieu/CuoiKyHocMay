const API_BASE = '/api'

async function parseResponse(res) {
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.detail || `Lỗi máy chủ (HTTP ${res.status})`)
  }
  return data
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`)
  return parseResponse(res)
}

export async function fetchModels() {
  const res = await fetch(`${API_BASE}/models`)
  return parseResponse(res)
}

export async function fetchSamples() {
  const res = await fetch(`${API_BASE}/samples`)
  return parseResponse(res)
}

export async function predictUpload(file, { tta = false, topK = 5 } = {}) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('tta', String(tta))
  formData.append('top_k', String(topK))

  const res = await fetch(`${API_BASE}/predict`, {
    method: 'POST',
    body: formData,
  })
  return parseResponse(res)
}

export async function predictSample(sampleId, { tta = false, topK = 5 } = {}) {
  const params = new URLSearchParams({ tta: String(tta), top_k: String(topK) })
  const res = await fetch(`${API_BASE}/samples/${encodeURIComponent(sampleId)}/predict?${params}`, {
    method: 'POST',
  })
  return parseResponse(res)
}
