import { api } from './client'

export function listUsers() {
  return api('/admin/users')
}

export function setUserRole(userId, role) {
  return api(`/admin/users/${userId}/role?role=${encodeURIComponent(role)}`, { method: 'PATCH' })
}

export function setUserActive(userId, isActive) {
  return api(`/admin/users/${userId}/active?is_active=${isActive}`, { method: 'PATCH' })
}

export function resetUserPassword(userId, newPassword) {
  return api(
    `/admin/users/${userId}/reset-password?new_password=${encodeURIComponent(newPassword)}`,
    { method: 'POST' },
  )
}

export function listOrders() {
  return api('/admin/orders')
}

export function listReviews() {
  return api('/admin/reviews')
}

export function deleteReview(reviewId) {
  return api(`/admin/reviews/${reviewId}`, { method: 'DELETE' })
}

export function createCategory(payload) {
  return api('/admin/categories', { method: 'POST', body: JSON.stringify(payload) })
}

export function deleteCategory(categoryId) {
  return api(`/admin/categories/${categoryId}`, { method: 'DELETE' })
}

export function createTeacher(payload) {
  return api('/admin/teachers', { method: 'POST', body: JSON.stringify(payload) })
}

export function updateTeacher(teacherId, payload) {
  return api(`/admin/teachers/${teacherId}`, { method: 'PATCH', body: JSON.stringify(payload) })
}

export function uploadTeacherPhoto(teacherId, file) {
  const body = new FormData()
  body.append('file', file)
  return api(`/admin/teachers/${teacherId}/photo`, { method: 'POST', body })
}

export function deleteTeacherPhoto(teacherId) {
  return api(`/admin/teachers/${teacherId}/photo`, { method: 'DELETE' })
}

export function deleteTeacher(teacherId) {
  return api(`/admin/teachers/${teacherId}`, { method: 'DELETE' })
}

export function listAdminCourses() {
  return api('/admin/courses')
}

export function listHomeCoursesAdmin() {
  return api('/admin/home-courses')
}

export function setCourseHomeFeature(courseId, { featured_on_home, home_order = 0 }) {
  return api(`/admin/courses/${courseId}/home`, {
    method: 'PATCH',
    body: JSON.stringify({ featured_on_home, home_order }),
  })
}

export function getAdminCourse(courseId) {
  return api(`/admin/courses/${courseId}`)
}

export function createCourse(payload) {
  return api('/admin/courses', { method: 'POST', body: JSON.stringify(payload) })
}

export function updateCourse(courseId, payload) {
  return api(`/admin/courses/${courseId}`, { method: 'PATCH', body: JSON.stringify(payload) })
}

export function uploadCourseCover(courseId, file) {
  const body = new FormData()
  body.append('file', file)
  return api(`/admin/courses/${courseId}/cover`, { method: 'POST', body })
}

export function deleteCourseCover(courseId) {
  return api(`/admin/courses/${courseId}/cover`, { method: 'DELETE' })
}

export function deleteCourse(courseId) {
  return api(`/admin/courses/${courseId}`, { method: 'DELETE' })
}

export function createModule(courseId, payload) {
  return api(`/admin/courses/${courseId}/modules`, { method: 'POST', body: JSON.stringify(payload) })
}

export function createLesson(moduleId, payload) {
  return api(`/admin/modules/${moduleId}/lessons`, { method: 'POST', body: JSON.stringify(payload) })
}

export function createMaterial(lessonId, { type, content, order_index, file }) {
  const body = new FormData()
  body.append('type', type)
  body.append('order_index', String(order_index ?? 0))
  if (content != null && content !== '') body.append('content', content)
  if (file) body.append('file', file)
  return api(`/admin/lessons/${lessonId}/materials`, { method: 'POST', body })
}

export function deleteModule(moduleId) {
  return api(`/admin/modules/${moduleId}`, { method: 'DELETE' })
}

export function deleteLesson(lessonId) {
  return api(`/admin/lessons/${lessonId}`, { method: 'DELETE' })
}

export function deleteMaterial(materialId) {
  return api(`/admin/materials/${materialId}`, { method: 'DELETE' })
}
