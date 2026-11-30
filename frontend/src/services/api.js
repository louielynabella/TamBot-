// Every backend call goes through this file so pages never build URLs themselves.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) throw new Error(`${options.method ?? 'GET'} ${path} failed: ${res.status}`)
  return res.json()
}

export const getHealth = () => request('/api/health')
