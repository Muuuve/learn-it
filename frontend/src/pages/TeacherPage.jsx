import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { getTeacher, listCourses } from '../api/courses'
import { mediaUrl } from '../api/client'
import CourseCard from '../components/CourseCard'
import styles from './TeacherPage.module.css'

export default function TeacherPage() {
  const { id } = useParams()
  const [teacher, setTeacher] = useState(null)
  const [courses, setCourses] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([getTeacher(id), listCourses({ sort: 'popularity' })])
      .then(([teacherData, courseData]) => {
        setTeacher(teacherData)
        setCourses(courseData.filter((c) => String(c.teacher?.id) === String(id)))
      })
      .catch((err) => setError(err.message))
  }, [id])

  if (error) return <div className="container page">{error}</div>
  if (!teacher) return <div className="container page">Загрузка…</div>

  return (
    <section className={`container page ${styles.page}`}>
      <div className={styles.head}>
        <div className={styles.photo}>
          {teacher.photo_path ? (
            <img src={mediaUrl(teacher.photo_path)} alt="" />
          ) : (
            <span>{teacher.name.slice(0, 1)}</span>
          )}
        </div>
        <div>
          <h1>{teacher.name}</h1>
          <p>{teacher.experience_years} лет опыта</p>
          <p className={styles.bio}>{teacher.bio || 'Описание преподавателя появится позже'}</p>
        </div>
      </div>
      <h2>Курсы преподавателя</h2>
      <div className={styles.grid}>
        {courses.map((course, index) => (
          <CourseCard key={course.id} course={course} index={index} />
        ))}
      </div>
      {!courses.length && <p>Пока нет курсов</p>}
    </section>
  )
}
