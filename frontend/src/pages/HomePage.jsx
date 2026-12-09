import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listHomeCourses } from '../api/courses'
import CourseCarousel from '../components/CourseCarousel'
import styles from './HomePage.module.css'

export default function HomePage() {
  const [courses, setCourses] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    listHomeCourses()
      .then(setCourses)
      .catch((err) => setError(err.message))
  }, [])

  return (
    <section className={`container ${styles.page}`}>
      <div className={styles.hero}>
        <h1>Самые популярные курсы</h1>
        <Link to="/courses" className={styles.cta}>Каталог курсов</Link>
      </div>
      {error ? <p className={styles.error}>{error}</p> : <CourseCarousel courses={courses} />}
    </section>
  )
}
