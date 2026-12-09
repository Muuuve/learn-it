import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import * as cartApi from '../api/cart'
import { useAuth } from './AuthContext'

const CartContext = createContext(null)

export function CartProvider({ children }) {
  const { isAuth } = useAuth()
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)

  const refresh = useCallback(async () => {
    if (!isAuth) {
      setItems([])
      return
    }
    setLoading(true)
    try {
      const data = await cartApi.getCart()
      setItems(data || [])
    } catch {
      setItems([])
    } finally {
      setLoading(false)
    }
  }, [isAuth])

  useEffect(() => {
    refresh()
  }, [refresh])

  const add = useCallback(async (courseId) => {
    await cartApi.addToCart(courseId)
    await refresh()
  }, [refresh])

  const remove = useCallback(async (courseId) => {
    await cartApi.removeFromCart(courseId)
    await refresh()
  }, [refresh])

  const checkout = useCallback(async () => {
    const order = await cartApi.createOrder()
    const paid = await cartApi.payOrder(order.id)
    await refresh()
    return paid
  }, [refresh])

  const value = useMemo(
    () => ({ items, loading, count: items.length, refresh, add, remove, checkout }),
    [items, loading, refresh, add, remove, checkout],
  )

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart must be used within CartProvider')
  return ctx
}
