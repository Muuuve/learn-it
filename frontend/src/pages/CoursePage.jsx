import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { mediaUrl } from '../api/client'
import { createReview, deleteMyReview, getCourse, listCourseReviews } from '../api/courses'
import { addFavorite, removeFavorite, listFavorites } from '../api/learning'
import { useAuth } from '../contexts/AuthContext'
import { useCart } from '../contexts/CartContext'
import { useConfirm } from '../contexts/ConfirmContext'
import { pluralPhrase } from '../utils/plural'
import styles from './CoursePage.module.css'

const MATERIAL_LABELS = {
  text: 'Текст',
  document: 'Документ',
  test: 'Тест',
}

function formatPrice(price) {
  const value = Number(price)
  if (!value) return 'Бесплатно'
  return `${value.toLocaleString('ru-RU')} ₽`
}

function parseTestQuestions(content) {
  if (!content) return []
  try {
    const data = typeof content === 'string' ? JSON.parse(content) : content
    return Array.isArray(data?.questions) ? data.questions : []
  } catch {
    return []
  }
}

function TestPreview({ content }) {
  const questions = parseTestQuestions(content)
  return (
    <div className={styles.previewTest}>
      {questions.map((question, index) => (
        <div key={String(question.id)} className={styles.previewQuestion}>
          <p>
            {index + 1}. {question.text}
          </p>
          <ul>
            {(question.options || []).map((option) => (
              <li key={String(option.id)}>{option.text}</li>
            ))}
          </ul>
        </div>
      ))}
      {!questions.length && <p className={styles.previewEmpty}>Вопросы теста недоступны</p>}
      <p className={styles.previewHint}>Проверка ответов доступна после покупки курса</p>
    </div>
  )
}

function FreeLessonPreview({ materials }) {
  if (!materials?.length) {
    return <p className={styles.previewEmpty}>Материалы этого урока пока не добавлены</p>
  }

  return (
    <div className={styles.previewBody}>
      {materials.map((material) => (
        <article key={material.id} className={styles.previewMaterial}>
          <h4>{MATERIAL_LABELS[material.type] || material.type}</h4>
          {material.type === 'text' && (
            <div className={styles.previewText}>{material.content}</div>
          )}
          {material.type === 'test' && <TestPreview content={material.content} />}
          {material.type === 'document' && (
            <div className={styles.previewFile}>
              <p>{material.original_name || MATERIAL_LABELS.document}</p>
              {material.file_path ? (
                <a href={mediaUrl(material.file_path)} target="_blank" rel="noreferrer">
                  Открыть файл
                </a>
              ) : (
                <p className={styles.previewEmpty}>Файл ещё не загружен</p>
              )}
            </div>
          )}
        </article>
      ))}
    </div>
  )
}

export default function CoursePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { isAuth, user } = useAuth()
  const { add } = useCart()
  const confirm = useConfirm()
  const [course, setCourse] = useState(null)
  const [reviews, setReviews] = useState([])
  const [fav, setFav] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [reviewForm, setReviewForm] = useState({ rating: 5, text: '' })
  const [openPreviewId, setOpenPreviewId] = useState(null)

  useEffect(() => {
    Promise.all([getCourse(id), listCourseReviews(id)])
      .then(([courseData, reviewData]) => {
        setCourse(courseData)
        setReviews(reviewData)
      })
      .catch((err) => setError(err.message))
  }, [id])

  useEffect(() => {
    if (!isAuth || course?.is_enrolled) return
    listFavorites()
      .then((items) => setFav(items.some((item) => String(item.id) === String(id))))
      .catch(() => setFav(false))
  }, [id, isAuth, course?.is_enrolled])

  async function onAddToCart() {
    if (!isAuth) {
      navigate('/login', { state: { from: `/courses/${id}` } })
      return
    }
    try {
      await add(Number(id))
      setMessage('Курс добавлен в корзину')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onBuy() {
    await onAddToCart()
    if (isAuth) navigate('/cart')
  }

  async function toggleFavorite() {
    if (!isAuth) {
      navigate('/login', { state: { from: `/courses/${id}` } })
      return
    }
    try {
      if (fav) {
        await removeFavorite(id)
        setFav(false)
      } else {
        await addFavorite(id)
        setFav(true)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  async function submitReview(event) {
    event.preventDefault()
    if (!isAuth) {
      navigate('/login', { state: { from: `/courses/${id}` } })
      return
    }
    try {
      const created = await createReview(id, reviewForm)
      setReviews((prev) => [created, ...prev])
      setReviewForm({ rating: 5, text: '' })
      setMessage('Отзыв опубликован')
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeleteMyReview() {
    const ok = await confirm({
      message: 'Удалить свой отзыв?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteMyReview(id)
      setReviews((prev) => prev.filter((item) => Number(item.user_id) !== Number(user?.id)))
      setMessage('Отзыв удалён')
      const refreshed = await getCourse(id)
      setCourse(refreshed)
    } catch (err) {
      setError(err.message)
    }
  }

  if (error && !course) return <div className="container page">{error}</div>
  if (!course) return <div className="container page">Загрузка…</div>

  const owned = Boolean(course.is_enrolled)
  const myReview = reviews.find((item) => Number(item.user_id) === Number(user?.id)) || null

  return (
    <section className={`container ${styles.page}`}>
      <div className={styles.main}>
        <h1>{course.title}</h1>
        <p className={styles.desc}>{course.description}</p>
        <p className={styles.meta}>
          ★ {Number(course.rating_avg).toFixed(1)} · {pluralPhrase(reviews.length, ['отзыв', 'отзыва', 'отзывов'])}
          {course.teacher ? ` · ${course.teacher.name}` : ''}
        </p>

        <h2>Программа курса</h2>
        <div className={styles.program}>
          {(course.modules || []).map((module) => (
            <details key={module.id} open>
              <summary>{module.title}</summary>
              <ul>
                {(module.lessons || []).map((lesson) => {
                  const isFree = Boolean(lesson.is_free_preview)
                  const isOpen = openPreviewId === lesson.id

                  if (!isFree) {
                    return (
                      <li key={lesson.id} className={styles.lessonRow}>
                        <span className={styles.lessonTitle}>{lesson.title}</span>
                        <span className={styles.lessonMeta}>{lesson.duration_min} мин</span>
                      </li>
                    )
                  }

                  return (
                    <li key={lesson.id} className={styles.lessonItem}>
                      <button
                        type="button"
                        className={`${styles.lessonToggle} ${isOpen ? styles.lessonToggleOpen : ''}`}
                        aria-expanded={isOpen}
                        onClick={() => setOpenPreviewId(isOpen ? null : lesson.id)}
                      >
                        <span className={styles.lessonTitle}>
                          {lesson.title}
                          <span className={styles.free}>бесплатно</span>
                        </span>
                        <span className={styles.lessonMeta}>{lesson.duration_min} мин</span>
                      </button>
                      {isOpen && (
                        <div className={styles.preview}>
                          <FreeLessonPreview materials={lesson.materials} />
                        </div>
                      )}
                    </li>
                  )
                })}
              </ul>
            </details>
          ))}
        </div>

        <h2>Отзывы студентов</h2>
        <div className={styles.reviews}>
          {reviews.map((review) => {
            const isMine = Number(review.user_id) === Number(user?.id)
            return (
              <article key={review.id} className={styles.review}>
                <div className={styles.reviewTop}>
                  <strong>{review.author_name || 'Студент'}</strong>
                  {isMine && (
                    <button type="button" className={styles.reviewDelete} onClick={onDeleteMyReview}>
                      Удалить
                    </button>
                  )}
                </div>
                <div>★ {review.rating}</div>
                <p>{review.text || 'Без текста'}</p>
              </article>
            )
          })}
          {!reviews.length && <p>Пока нет отзывов</p>}
        </div>

        {owned && !myReview && (
          <form className={styles.reviewForm} onSubmit={submitReview}>
            <h3>Поделитесь своим мнением</h3>
            <label>
              Оценка
              <select
                value={reviewForm.rating}
                onChange={(e) => setReviewForm((f) => ({ ...f, rating: Number(e.target.value) }))}
              >
                {[5, 4, 3, 2, 1].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </label>
            <textarea
              value={reviewForm.text}
              onChange={(e) => setReviewForm((f) => ({ ...f, text: e.target.value }))}
              placeholder="Ваш отзыв"
              rows={4}
            />
            <button type="submit">Опубликовать отзыв</button>
          </form>
        )}
      </div>

      <aside className={styles.side}>
        <div className={styles.buyCard}>
          <div className={styles.price}>{owned ? 'Куплено' : formatPrice(course.price)}</div>
          {owned ? (
            <Link to={`/learn/${course.id}`} className={styles.primary}>Перейти к обучению</Link>
          ) : (
            <>
              <button type="button" className={styles.primary} onClick={onBuy}>Купить</button>
              <button type="button" className={styles.secondary} onClick={onAddToCart}>Добавить в корзину</button>
              <button type="button" className={styles.ghost} onClick={toggleFavorite}>
                {fav ? 'В избранном' : 'В избранное'}
              </button>
            </>
          )}
          <ul className={styles.facts}>
            <li>{pluralPhrase(course.duration_weeks, ['неделя', 'недели', 'недель'])}</li>
            <li>{pluralPhrase((course.modules || []).length, ['модуль', 'модуля', 'модулей'])}</li>
            <li>Сертификат после прохождения</li>
          </ul>
          {message && <p className={styles.ok}>{message}</p>}
          {error && <p className={styles.err}>{error}</p>}
        </div>

        {course.teacher && (
          <div className={styles.teacher}>
            <h3>Преподаватель</h3>
            <div className={styles.teacherHead}>
              <div className={styles.teacherPhoto}>
                {course.teacher.photo_path ? (
                  <img src={mediaUrl(course.teacher.photo_path)} alt="" />
                ) : (
                  <span>{(course.teacher.name || '?').slice(0, 1)}</span>
                )}
              </div>
              <div>
                <p className={styles.teacherName}>{course.teacher.name}</p>
                <p className={styles.muted}>{course.teacher.experience_years} лет опыта</p>
              </div>
            </div>
            <Link to={`/teachers/${course.teacher.id}`}>Все курсы преподавателя →</Link>
          </div>
        )}
      </aside>
    </section>
  )
}
