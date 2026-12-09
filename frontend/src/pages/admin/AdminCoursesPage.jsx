import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  createCourse,
  deleteCourse,
  deleteCourseCover,
  listAdminCourses,
  updateCourse,
  uploadCourseCover,
} from '../../api/admin'
import { listCategories, listTeachers } from '../../api/courses'
import ImagePicker from '../../components/ImagePicker'
import { useConfirm } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

const emptyForm = {
  title: '',
  description: '',
  category_id: '',
  teacher_id: '',
  price: '0',
  duration_weeks: 1,
  coverFile: null,
}

export default function AdminCoursesPage() {
  const confirm = useConfirm()
  const [courses, setCourses] = useState([])
  const [categories, setCategories] = useState([])
  const [teachers, setTeachers] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editId, setEditId] = useState(null)
  const [fileKey, setFileKey] = useState(0)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const editingCourse = courses.find((item) => item.id === editId) || null

  async function load() {
    const [courseData, categoryData, teacherData] = await Promise.all([
      listAdminCourses(),
      listCategories(),
      listTeachers(),
    ])
    setCourses(courseData)
    setCategories(categoryData)
    setTeachers(teacherData)
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  function resetForm() {
    setForm(emptyForm)
    setEditId(null)
    setFileKey((key) => key + 1)
  }

  function toPayload(source) {
    return {
      title: source.title,
      description: source.description || '',
      category_id: source.category_id ? Number(source.category_id) : null,
      teacher_id: source.teacher_id ? Number(source.teacher_id) : null,
      price: source.price,
      duration_weeks: Number(source.duration_weeks) || 1,
    }
  }

  async function onSubmit(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      if (editId) {
        await updateCourse(editId, toPayload(form))
        if (form.coverFile) {
          await uploadCourseCover(editId, form.coverFile)
        }
        setMessage('Курс обновлён')
      } else {
        const created = await createCourse({ ...toPayload(form), is_published: false })
        if (form.coverFile) {
          await uploadCourseCover(created.id, form.coverFile)
        }
        setMessage('Курс создан')
      }
      resetForm()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  function startEdit(course) {
    setEditId(course.id)
    setForm({
      title: course.title || '',
      description: course.description || '',
      category_id: course.category?.id || '',
      teacher_id: course.teacher?.id || '',
      price: String(course.price ?? '0'),
      duration_weeks: course.duration_weeks || 1,
      coverFile: null,
    })
    setFileKey((key) => key + 1)
  }

  async function onDelete(id) {
    const ok = await confirm({
      message: 'Удалить курс целиком?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteCourse(id)
      if (editId === id) resetForm()
      await load()
      setMessage('Курс удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeleteCover() {
    if (!editId) {
      setForm((f) => ({ ...f, coverFile: null }))
      setFileKey((key) => key + 1)
      return
    }
    if (!form.coverFile && !editingCourse?.cover_path) return
    if (form.coverFile) {
      setForm((f) => ({ ...f, coverFile: null }))
      setFileKey((key) => key + 1)
      return
    }
    const ok = await confirm({
      message: 'Удалить обложку курса?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteCourseCover(editId)
      await load()
      setForm((f) => ({ ...f, coverFile: null }))
      setFileKey((key) => key + 1)
      setMessage('Обложка удалена')
    } catch (err) {
      setError(err.message)
    }
  }

  async function togglePublished(course) {
    setError('')
    setMessage('')
    try {
      await updateCourse(course.id, { is_published: !course.is_published })
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Курсы</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <form className={`${styles.panel} ${styles.form}`} onSubmit={onSubmit}>
        <h2>{editId ? `Редактирование #${editId}` : 'Новый курс'}</h2>
        <div className={styles.formGrid}>
          <label className={styles.full}>
            Название
            <input
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
              required
            />
          </label>
          <label className={styles.full}>
            Описание
            <textarea
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>
          <label>
            Категория
            <select
              value={form.category_id}
              onChange={(e) => setForm((f) => ({ ...f, category_id: e.target.value }))}
            >
              <option value="">—</option>
              {categories.map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>
            Преподаватель
            <select
              value={form.teacher_id}
              onChange={(e) => setForm((f) => ({ ...f, teacher_id: e.target.value }))}
            >
              <option value="">—</option>
              {teachers.map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>
            Цена
            <input
              type="number"
              min="0"
              step="0.01"
              value={form.price}
              onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))}
            />
          </label>
          <label>
            Недель
            <input
              type="number"
              min="1"
              value={form.duration_weeks}
              onChange={(e) => setForm((f) => ({ ...f, duration_weeks: e.target.value }))}
            />
          </label>
          <div className={styles.full}>
            <ImagePicker
              label="Логотип / обложка курса"
              fileKey={fileKey}
              file={form.coverFile}
              existingPath={!form.coverFile ? editingCourse?.cover_path : null}
              onFileChange={(file) => setForm((f) => ({ ...f, coverFile: file }))}
              onRemove={form.coverFile || editingCourse?.cover_path ? onDeleteCover : undefined}
            />
          </div>
        </div>
        <div className={styles.actions}>
          <button type="submit" className={styles.btn}>
            {editId ? 'Сохранить' : 'Создать'}
          </button>
          {editId && (
            <button type="button" className={styles.btnGhost} onClick={resetForm}>
              Отмена
            </button>
          )}
        </div>
      </form>

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Название</th>
              <th>Цена</th>
              <th>Статус</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
            {courses.map((course) => (
              <tr key={course.id}>
                <td>{course.id}</td>
                <td>
                  <strong>{course.title}</strong>
                  <div className={styles.muted}>
                    {course.category?.name || 'без категории'} · {course.teacher?.name || 'без преподавателя'}
                  </div>
                </td>
                <td>{Number(course.price).toLocaleString('ru-RU')} ₽</td>
                <td>{course.is_published ? 'опубликован' : 'черновик'}</td>
                <td>
                  <div className={styles.actions}>
                    <Link className={styles.btnNav} to={`/admin/courses/${course.id}`}>
                      Структура
                    </Link>
                    <button type="button" className={styles.btnEdit} onClick={() => startEdit(course)}>
                      Изменить
                    </button>
                    <button
                      type="button"
                      className={course.is_published ? styles.btnMute : styles.btnSuccess}
                      onClick={() => togglePublished(course)}
                    >
                      {course.is_published ? 'Снять' : 'Опубликовать'}
                    </button>
                    <button type="button" className={styles.btnDanger} onClick={() => onDelete(course.id)}>
                      Удалить
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!courses.length && <p className={styles.muted}>Курсов нет</p>}
      </div>
    </section>
  )
}
