import { useNavigate } from 'react-router-dom'
import { mediaUrl } from '../api/client'
import styles from './CourseCard.module.css'

const PASTELS = [
  'var(--pastel-1)',
  'var(--pastel-2)',
  'var(--pastel-3)',
  'var(--pastel-4)',
  'var(--pastel-5)',
  'var(--pastel-6)',
]

function formatPrice(price) {
  const value = Number(price)
  if (!value) return 'Бесплатно'
  return `${value.toLocaleString('ru-RU')} ₽`
}

export default function CourseCard({ course, index = 0 }) {
  const navigate = useNavigate()
  const cover = mediaUrl(course.cover_path)
  const href = `/courses/${course.id}`
  const owned = Boolean(course.is_enrolled)

  function goToCourse() {
    navigate(href)
  }

  return (
    <article
      className={styles.card}
      style={{ background: PASTELS[index % PASTELS.length] }}
      onClick={goToCourse}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          goToCourse()
        }
      }}
      role="link"
      tabIndex={0}
    >
      <div className={styles.top}>
        <span className={styles.category}>{course.category?.name || 'Курс'}</span>
        <h3 className={styles.title}>{course.title}</h3>
        <p className={styles.meta}>
          {course.teacher?.name || 'Автор'} · {course.duration_weeks} нед.
        </p>
      </div>
      <div className={styles.media}>
        {cover ? <img src={cover} alt="" /> : <span>learn it</span>}
      </div>
      <div className={styles.bottom}>
        <div>
          <strong>{owned ? 'Куплено' : formatPrice(course.price)}</strong>
          <div className={styles.rating}>★ {Number(course.rating_avg).toFixed(1)}</div>
        </div>
        {!owned && (
          <button
            type="button"
            className={styles.btn}
            onClick={(event) => {
              event.stopPropagation()
              goToCourse()
            }}
          >
            Купить
          </button>
        )}
      </div>
    </article>
  )
}
