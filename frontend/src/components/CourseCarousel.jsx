import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { mediaUrl } from '../api/client'
import styles from './CourseCarousel.module.css'

const PASTELS = [
  'var(--pastel-1)',
  'var(--pastel-2)',
  'var(--pastel-3)',
  'var(--pastel-4)',
  'var(--pastel-5)',
]

function formatPrice(price) {
  const value = Number(price)
  if (!value) return 'Бесплатно'
  return `${value.toLocaleString('ru-RU')} ₽`
}

export default function CourseCarousel({ courses = [] }) {
  const navigate = useNavigate()
  const items = useMemo(() => courses.slice(0, 8), [courses])
  const [active, setActive] = useState(0)

  useEffect(() => {
    if (items.length < 2) return undefined
    const timer = setInterval(() => {
      setActive((prev) => (prev + 1) % items.length)
    }, 4200)
    return () => clearInterval(timer)
  }, [items.length])

  if (!items.length) {
    return <p className={styles.empty}>Пока нет опубликованных курсов</p>
  }

  function offsetOf(index) {
    const len = items.length
    let diff = index - active
    if (diff > len / 2) diff -= len
    if (diff < -len / 2) diff += len
    return diff
  }

  function goToCourse(courseId) {
    navigate(`/courses/${courseId}`)
  }

  return (
    <div className={styles.wrap}>
      <div className={styles.stage} aria-roledescription="carousel">
        {items.map((course, index) => {
          const offset = offsetOf(index)
          const abs = Math.abs(offset)
          if (abs > 2) return null
          const cover = mediaUrl(course.cover_path)
          return (
            <article
              key={course.id}
              className={`${styles.card} ${abs === 0 ? styles.active : ''}`}
              style={{
                background: PASTELS[index % PASTELS.length],
                transform: `translateX(${offset * 58}%) scale(${1 - abs * 0.12}) rotate(${offset * 4}deg)`,
                zIndex: 10 - abs,
                opacity: abs === 2 ? 0.45 : 1,
              }}
              onClick={() => {
                if (abs === 0) goToCourse(course.id)
                else setActive(index)
              }}
              onKeyDown={(event) => {
                if (abs !== 0) return
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  goToCourse(course.id)
                }
              }}
              role={abs === 0 ? 'link' : undefined}
              tabIndex={abs === 0 ? 0 : -1}
            >
              <h3>{course.title}</h3>
              <p>{course.description?.slice(0, 90) || 'Краткое описание'}</p>
              <div className={styles.media}>
                {cover ? <img src={cover} alt="" /> : <span>LOGO</span>}
              </div>
              <div className={styles.row}>
                <strong>{course.is_enrolled ? 'Куплено' : formatPrice(course.price)}</strong>
                {!course.is_enrolled && (
                  <button
                    type="button"
                    className={styles.buy}
                    onClick={(event) => {
                      event.stopPropagation()
                      goToCourse(course.id)
                    }}
                  >
                    Купить
                  </button>
                )}
              </div>
            </article>
          )
        })}
      </div>

      <div className={styles.controls}>
        <button
          type="button"
          aria-label="Предыдущий"
          onClick={() => setActive((prev) => (prev - 1 + items.length) % items.length)}
        >
          ‹
        </button>
        <div className={styles.dots}>
          {items.map((course, index) => (
            <button
              key={course.id}
              type="button"
              aria-label={`Слайд ${index + 1}`}
              className={index === active ? styles.dotActive : styles.dot}
              onClick={() => setActive(index)}
            />
          ))}
        </div>
        <button
          type="button"
          aria-label="Следующий"
          onClick={() => setActive((prev) => (prev + 1) % items.length)}
        >
          ›
        </button>
      </div>
    </div>
  )
}
