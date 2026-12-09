const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

/** POST a fundus image to /predict. Throws Error(message) using the API's {error:{message}} shape. */
export async function predict(file, { heatmap = true } = {}) {
  const body = new FormData()
  body.append('image', file)
  let res
  try {
    res = await fetch(`${API}/predict?heatmap=${heatmap}`, { method: 'POST', body })
  } catch {
    throw new Error('network')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new Error(data?.error?.message || `Request failed (${res.status})`)
  return data
}
