import { translateApiDetail } from './errors'

const TOKEN_KEY = 'learnit_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export function mediaUrl(path) {
  if (!path) return null
  if (path.startsWith('http')) return path
  return `/media/${path.replace(/^\/+/, '')}`
}

export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {})
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`/api${path}`, { ...options, headers })
  if (response.status === 204) return null

  const text = await response.text()
  let data = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }

  if (!response.ok) {
    const message = translateApiDetail(
      data?.detail,
      translateApiDetail(response.statusText, 'Запрос не выполнен'),
    )
    const error = new Error(message)
    error.status = response.status
    error.data = data
    throw error
  }

  return data
}
