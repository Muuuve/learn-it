import { api } from './client'

export function myCourses() {
  return api('/my/courses')
}

export function learnCourse(courseId) {
  return api(`/courses/${courseId}/learn`)
}

export function courseProgress(courseId) {
  return api(`/courses/${courseId}/progress`)
}

export function completeMaterial(materialId) {
  return api(`/materials/${materialId}/complete`, { method: 'POST' })
}

export function submitTest(materialId, answers) {
  return api(`/materials/${materialId}/submit-test`, {
    method: 'POST',
    body: JSON.stringify({ answers }),
  })
}

export function completeLesson(lessonId) {
  return api(`/lessons/${lessonId}/complete`, { method: 'POST' })
}

export function issueCertificate(courseId) {
  return api(`/courses/${courseId}/certificate`, { method: 'POST' })
}

export function listCertificates() {
  return api('/certificates')
}

export function certificateDownloadUrl(id) {
  return `/api/certificates/${id}/download`
}

export function listFavorites() {
  return api('/favorites')
}

export function addFavorite(courseId) {
  return api(`/favorites/${courseId}`, { method: 'POST' })
}

export function removeFavorite(courseId) {
  return api(`/favorites/${courseId}`, { method: 'DELETE' })
}
