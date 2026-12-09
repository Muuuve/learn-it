import { useEffect, useState } from 'react'
import { deleteReview, listReviews } from '../../api/admin'
import { useConfirm } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

export default function AdminReviewsPage() {
  const confirm = useConfirm()
  const [reviews, setReviews] = useState([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function load() {
    setReviews(await listReviews())
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  async function onDelete(id) {
    const ok = await confirm({
      message: 'Удалить отзыв?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteReview(id)
      setReviews((prev) => prev.filter((item) => item.id !== id))
      setMessage('Отзыв удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Отзывы</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Курс</th>
              <th>Автор</th>
              <th>Оценка</th>
              <th>Текст</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {reviews.map((review) => (
              <tr key={review.id}>
                <td>{review.id}</td>
                <td>#{review.course_id}</td>
                <td>{review.author_name || review.user_id}</td>
                <td>{review.rating}</td>
                <td>{review.text || '—'}</td>
                <td>
                  <button type="button" className={styles.btnDanger} onClick={() => onDelete(review.id)}>
                    Удалить
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!reviews.length && !error && <p className={styles.muted}>Отзывов нет</p>}
      </div>
    </section>
  )
}
