// All calls to the FastAPI backend live here.
// In dev, Vite proxies /api to http://localhost:8000 (see vite.config.js).
// Set VITE_API_BASE to point at a backend on another host.
const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export class NotFoundError extends Error {}

async function request(path, options) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (res.status === 404) {
    const body = await res.json().catch(() => ({}));
    throw new NotFoundError(body.detail || "Not found");
  }
  if (!res.ok) throw new Error(`Server error ${res.status}`);
  return res.json();
}

const enc = encodeURIComponent;

export const getStock = (ticker) => request(`/api/stock/${enc(ticker)}`);

export const addFavorite = (ticker) =>
  request(`/api/favorites/${enc(ticker)}`, { method: "POST" });

export const removeFavorite = (ticker) =>
  request(`/api/favorites/${enc(ticker)}`, { method: "DELETE" });

export const getFavorites = (sector) =>
  request(sector ? `/api/favorites?sector=${enc(sector)}` : "/api/favorites");

export const getSectors = () => request("/api/sectors");
