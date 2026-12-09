import { useEffect, useMemo, useState } from 'react'
import { listAdminCourses, listHomeCoursesAdmin, setCourseHomeFeature } from '../../api/admin'
import { useConfirm } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

export default function AdminHomeCoursesPage() {
  const confirm = useConfirm()
  const [allCourses, setAllCourses] = useState([])
  const [homeCourses, setHomeCourses] = useState([])
  const [selectedId, setSelectedId] = useState('')
  const [homeOrder, setHomeOrder] = useState(0)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function load() {
    const [all, home] = await Promise.all([listAdminCourses(), listHomeCoursesAdmin()])
    setAllCourses(all)
    setHomeCourses(home)
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  const availableCourses = useMemo(() => {
    const featuredIds = new Set(homeCourses.map((item) => item.id))
    return allCourses.filter((item) => item.is_published && !featuredIds.has(item.id))
  }, [allCourses, homeCourses])

  async function onAdd(event) {
    event.preventDefault()
    if (!selectedId) return
    setError('')
    setMessage('')
    try {
      await setCourseHomeFeature(Number(selectedId), {
        featured_on_home: true,
        home_order: Number(homeOrder) || 0,
      })
      setSelectedId('')
      setHomeOrder(0)
      await load()
      setMessage('Курс добавлен на главную')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onRemove(courseId) {
    const ok = await confirm({
      message: 'Убрать курс с главной страницы?',
      confirmLabel: 'Убрать',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await setCourseHomeFeature(courseId, { featured_on_home: false, home_order: 0 })
      await load()
      setMessage('Курс убран с главной')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onChangeOrder(course, value) {
    setError('')
    setMessage('')
    try {
      await setCourseHomeFeature(course.id, {
        featured_on_home: true,
        home_order: Number(value) || 0,
      })
      await load()
      setMessage('Порядок обновлён')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Курсы на главной</h1>
      <p className={styles.muted}>
        Эти курсы показываются в карусели на главной странице. Добавлять можно только опубликованные.
      </p>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <form className={`${styles.panel} ${styles.form}`} onSubmit={onAdd}>
        <h2>Добавить курс на главную</h2>
        <div className={styles.formGrid}>
          <label className={styles.full}>
            Курс
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              required
            >
              <option value="">Выберите курс</option>
              {availableCourses.map((course) => (
                <option key={course.id} value={course.id}>
                  #{course.id} — {course.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Порядок
            <input
              type="number"
              value={homeOrder}
              onChange={(e) => setHomeOrder(e.target.value)}
            />
          </label>
        </div>
        <button type="submit" className={styles.btn} disabled={!availableCourses.length}>
          Добавить
        </button>
        {!availableCourses.length && (
          <p className={styles.muted}>Нет доступных опубликованных курсов для добавления</p>
        )}
      </form>

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <h2>Сейчас на главной</h2>
        <table>
          <thead>
            <tr>
              <th>Порядок</th>
              <th>Курс</th>
              <th>Статус</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {homeCourses.map((course) => (
              <tr key={course.id}>
                <td>
                  <input
                    type="number"
                    style={{ width: 80 }}
                    value={course.home_order}
                    onChange={(e) => onChangeOrder(course, e.target.value)}
                  />
                </td>
                <td>
                  <strong>{course.title}</strong>
                  <div className={styles.muted}>#{course.id}</div>
                </td>
                <td>{course.is_published ? 'опубликован' : 'черновик'}</td>
                <td>
                  <button
                    type="button"
                    className={styles.btnMute}
                    onClick={() => onRemove(course.id)}
                  >
                    Убрать
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!homeCourses.length && <p className={styles.muted}>На главной пока нет курсов</p>}
      </div>
    </section>
  )
}
