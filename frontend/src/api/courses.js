import { api } from './client'

function toQuery(params = {}) {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return
    search.set(key, String(value))
  })
  const qs = search.toString()
  return qs ? `?${qs}` : ''
}

export function listCourses(params) {
  return api(`/courses${toQuery(params)}`)
}

export function listHomeCourses() {
  return api('/courses/home')
}

export function getCourse(id) {
  return api(`/courses/${id}`)
}

export function listCategories() {
  return api('/categories')
}

export function listTeachers(params = {}) {
  return api(`/teachers${toQuery(params)}`)
}

export function getTeacher(id) {
  return api(`/teachers/${id}`)
}

export function listCourseReviews(courseId) {
  return api(`/courses/${courseId}/reviews`)
}

export function createReview(courseId, payload) {
  return api(`/courses/${courseId}/reviews`, { method: 'POST', body: JSON.stringify(payload) })
}

export function deleteMyReview(courseId) {
  return api(`/courses/${courseId}/reviews/me`, { method: 'DELETE' })
}
