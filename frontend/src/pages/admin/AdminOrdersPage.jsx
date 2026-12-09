import { useEffect, useState } from 'react'
import { listOrders } from '../../api/admin'
import styles from './adminShared.module.css'

export default function AdminOrdersPage() {
  const [orders, setOrders] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    listOrders()
      .then(setOrders)
      .catch((err) => setError(err.message))
  }, [])

  return (
    <section className={styles.page}>
      <h1>Заказы</h1>
      {error && <p className={styles.error}>{error}</p>}

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Сумма</th>
              <th>Статус</th>
              <th>Дата</th>
              <th>Позиции</th>
              <th>Оплата</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((order) => (
              <tr key={order.id}>
                <td>{order.id}</td>
                <td>{Number(order.total).toLocaleString('ru-RU')} ₽</td>
                <td><span className={styles.badge}>{order.status}</span></td>
                <td>{new Date(order.created_at).toLocaleString('ru-RU')}</td>
                <td>
                  {(order.items || []).map((item) => (
                    <div key={item.id}>курс #{item.course_id} · {Number(item.price).toLocaleString('ru-RU')} ₽</div>
                  ))}
                </td>
                <td>
                  {order.payment
                    ? `${order.payment.status}${order.payment.paid_at ? ` · ${new Date(order.payment.paid_at).toLocaleString('ru-RU')}` : ''}`
                    : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!orders.length && !error && <p className={styles.muted}>Заказов пока нет</p>}
      </div>
    </section>
  )
}
