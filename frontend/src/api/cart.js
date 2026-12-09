import { api } from './client'

export function getCart() {
  return api('/cart')
}

export function addToCart(courseId) {
  return api('/cart', { method: 'POST', body: JSON.stringify({ course_id: courseId }) })
}

export function removeFromCart(courseId) {
  return api(`/cart/${courseId}`, { method: 'DELETE' })
}

export function createOrder() {
  return api('/orders', { method: 'POST' })
}

export function payOrder(orderId) {
  return api(`/orders/${orderId}/pay`, { method: 'POST' })
}

export function listOrders() {
  return api('/orders')
}
