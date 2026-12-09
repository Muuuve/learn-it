import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCart } from '../contexts/CartContext'
import styles from './CartPage.module.css'

function formatPrice(price) {
  const value = Number(price)
  if (!value) return 'Бесплатно'
  return `${value.toLocaleString('ru-RU')} ₽`
}

export default function CartPage() {
  const { items, remove, checkout, loading } = useCart()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [paying, setPaying] = useState(false)

  const total = items.reduce((sum, item) => sum + Number(item.course.price || 0), 0)

  async function onCheckout() {
    setPaying(true)
    setError('')
    try {
      await checkout()
      navigate('/me')
    } catch (err) {
      setError(err.message)
    } finally {
      setPaying(false)
    }
  }

  return (
    <section className={`container page ${styles.page}`}>
      <h1>Корзина</h1>
      {loading && <p>Загрузка…</p>}
      {!loading && !items.length && (
        <p>
          Корзина пуста. <Link to="/courses">Перейти в каталог</Link>
        </p>
      )}
      <div className={styles.list}>
        {items.map((item) => (
          <article key={item.id} className={styles.row}>
            <div>
              <h2>{item.course.title}</h2>
              <p>{formatPrice(item.course.price)}</p>
            </div>
            <button type="button" onClick={() => remove(item.course.id)}>Удалить</button>
          </article>
        ))}
      </div>
      {items.length > 0 && (
        <div className={styles.summary}>
          <strong>Итого: {formatPrice(total)}</strong>
          <button type="button" disabled={paying} onClick={onCheckout}>
            {paying ? 'Оплата…' : 'Оплатить'}
          </button>
        </div>
      )}
      {error && <p className={styles.error}>{error}</p>}
    </section>
  )
}
