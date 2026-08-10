const API_BASE = import.meta.env.VITE_API_URL || ''

export async function sendVoiceMessage(text, userId = 'demo_user') {
  const res = await fetch(`${API_BASE}/api/voice/respond`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, user_id: userId }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `Request failed (${res.status})`)
  }
  return res.json()
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/api/health`)
  return res.ok
}
