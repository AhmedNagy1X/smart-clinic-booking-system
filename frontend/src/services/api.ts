const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
export type User = { id: string; name: string; email: string; phone?: string; role: 'patient'|'doctor'|'clinic_staff'|'clinic_admin' }

export async function request<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('clinicToken')
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) },
  })
  const body = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) throw new Error(body?.detail || `Request failed (${response.status})`)
  return body as T
}

export const post = <T = any>(path: string, data?: unknown) => request<T>(path, { method: 'POST', body: JSON.stringify(data ?? {}) })
export const put = <T = any>(path: string, data: unknown) => request<T>(path, { method: 'PUT', body: JSON.stringify(data) })
export const patch = <T = any>(path: string, data: unknown) => request<T>(path, { method: 'PATCH', body: JSON.stringify(data) })
