import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listTeachers } from '../api/courses'
import { mediaUrl } from '../api/client'
import SearchField from '../components/SearchField'
import styles from './TeachersPage.module.css'

export default function TeachersPage() {
  const [teachers, setTeachers] = useState([])
  const [query, setQuery] = useState('')
  const [appliedQuery, setAppliedQuery] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    setError('')
    listTeachers(appliedQuery ? { q: appliedQuery } : {})
      .then(setTeachers)
      .catch((err) => setError(err.message))
  }, [appliedQuery])

  return (
    <section className={`container page ${styles.page}`}>
      <div className={styles.head}>
        <h1>Преподаватели</h1>
        <SearchField
          value={query}
          onChange={setQuery}
          onSubmit={(value) => setAppliedQuery(value.trim())}
          placeholder="Найти преподавателя"
          ariaLabel="Поиск преподавателя"
        />
      </div>
      {error && <p className={styles.error}>{error}</p>}
      <div className={styles.grid}>
        {teachers.map((teacher) => (
          <Link key={teacher.id} to={`/teachers/${teacher.id}`} className={styles.card}>
            <div className={styles.photo}>
              {teacher.photo_path ? (
                <img src={mediaUrl(teacher.photo_path)} alt="" />
              ) : (
                <span>{teacher.name.slice(0, 1)}</span>
              )}
            </div>
            <h2>{teacher.name}</h2>
            <p>{teacher.experience_years} лет опыта</p>
          </Link>
        ))}
      </div>
      {!teachers.length && !error && <p>Ничего не найдено</p>}
    </section>
  )
}
