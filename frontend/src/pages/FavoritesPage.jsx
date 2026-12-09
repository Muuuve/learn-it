import { useEffect, useState } from 'react'
import { listFavorites, removeFavorite } from '../api/learning'
import CourseCard from '../components/CourseCard'
import styles from './FavoritesPage.module.css'

export default function FavoritesPage() {
  const [courses, setCourses] = useState([])
  const [error, setError] = useState('')

  async function load() {
    try {
      const items = await listFavorites()
      setCourses(items.filter((course) => !course.is_enrolled))
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function onRemove(id) {
    await removeFavorite(id)
    setCourses((prev) => prev.filter((item) => item.id !== id))
  }

  return (
    <section className={`container page ${styles.page}`}>
      <h1>Избранное</h1>
      {error && <p className={styles.error}>{error}</p>}
      <div className={styles.grid}>
        {courses.map((course, index) => (
          <div key={course.id} className={styles.item}>
            <CourseCard course={course} index={index} />
            <button type="button" onClick={() => onRemove(course.id)}>Убрать</button>
          </div>
        ))}
      </div>
      {!courses.length && <p>Список избранного пуст</p>}
    </section>
  )
}
