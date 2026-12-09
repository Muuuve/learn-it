import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { certificateDownloadUrl, issueCertificate, listCertificates, myCourses } from '../api/learning'
import { getToken } from '../api/client'
import CourseCard from '../components/CourseCard'
import styles from './MyLearningPage.module.css'

export default function MyLearningPage() {
  const [courses, setCourses] = useState([])
  const [certs, setCerts] = useState([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([myCourses(), listCertificates()])
      .then(([courseData, certData]) => {
        setCourses(courseData)
        setCerts(certData)
      })
      .catch((err) => setError(err.message))
  }, [])

  const courseTitleById = useMemo(() => {
    const map = new Map()
    courses.forEach((course) => map.set(course.id, course.title))
    return map
  }, [courses])

  async function onCertificate(courseId) {
    setError('')
    setMessage('')
    try {
      const cert = await issueCertificate(courseId)
      setCerts((prev) => {
        if (prev.some((item) => item.id === cert.id)) return prev
        return [cert, ...prev]
      })
      setMessage('Сертификат готов')
    } catch (err) {
      setError(err.message)
    }
  }

  async function downloadCert(id) {
    const response = await fetch(certificateDownloadUrl(id), {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
    if (!response.ok) {
      setError('Не удалось скачать сертификат')
      return
    }
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `certificate-${id}.pdf`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <section className={`container page ${styles.page}`}>
      <h1>Моё обучение</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <h2>Мои курсы</h2>
      <div className={styles.courses}>
        {courses.map((course, index) => (
          <div key={course.id} className={styles.courseWrap}>
            <CourseCard course={course} index={index} />
            <div className={styles.actions}>
              <Link to={`/learn/${course.id}`}>Продолжить</Link>
              <button type="button" onClick={() => onCertificate(course.id)}>Сертификат</button>
            </div>
          </div>
        ))}
      </div>
      {!courses.length && <p>Пока нет купленных курсов</p>}

      <h2>Сертификаты</h2>
      <div className={styles.certs}>
        {certs.map((cert) => (
          <article key={cert.id} className={styles.cert}>
            <div>
              <strong>{courseTitleById.get(cert.course_id) || `Курс #${cert.course_id}`}</strong>
              <p>Код: {cert.code}</p>
            </div>
            <button type="button" onClick={() => downloadCert(cert.id)}>Скачать PDF</button>
          </article>
        ))}
        {!certs.length && <p>Сертификатов пока нет</p>}
      </div>
    </section>
  )
}
