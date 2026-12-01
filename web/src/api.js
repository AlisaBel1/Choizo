// All data comes from the backend cache (NFR-01): the client never talks to the shops.
const BASE = '/api'

export class ApiError extends Error {
  constructor(message, hint) { super(message); this.hint = hint }
}

async function req(path, opts) {
  let r
  try { r = await fetch(BASE + path, opts) } catch { throw new ApiError('No connection to the app server.', 'Check that npm run dev is still running.') }
  if (r.ok) return r.json()
  let body = {}
  try { body = await r.json() } catch { /* not JSON */ }
  throw new ApiError(body.detail || `Server answered ${r.status}.`, body.hint || 'Check the backend terminal for the error.')
}

export const getHealth = () => req('/health')
export const getProducts = (q) => req('/products' + (q ? `?q=${encodeURIComponent(q)}` : ''))
export const getBasket = (ids, cards) =>
  req('/basket', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ product_ids: ids, cards }) })
export const getReview = () => req('/review')
export const decide = (id, decision) =>
  req(`/review/${id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ decision }) })
