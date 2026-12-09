import { api, setToken } from './client'

export async function register(payload) {
  return api('/auth/register', { method: 'POST', body: JSON.stringify(payload) })
}

export async function login(payload) {
  const data = await api('/auth/login', { method: 'POST', body: JSON.stringify(payload) })
  setToken(data.access_token)
  return data
}

export async function logout() {
  setToken(null)
}

export async function fetchMe() {
  return api('/auth/me')
}

export async function updateMe(payload) {
  return api('/users/me', { method: 'PATCH', body: JSON.stringify(payload) })
}

export async function changePassword(payload) {
  return api('/users/me/change-password', { method: 'POST', body: JSON.stringify(payload) })
}
