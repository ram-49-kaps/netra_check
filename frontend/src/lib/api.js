// In development, use Vite's proxy so the browser does not need backend CORS.
// Production builds can set VITE_API_URL to the deployed API origin.
const API = import.meta.env.DEV ? '' : (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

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
