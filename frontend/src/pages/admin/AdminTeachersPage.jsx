import { useEffect, useState } from 'react'
import { mediaUrl } from '../../api/client'
import {
  createTeacher,
  deleteTeacher,
  deleteTeacherPhoto,
  updateTeacher,
  uploadTeacherPhoto,
} from '../../api/admin'
import { listTeachers } from '../../api/courses'
import ImagePicker from '../../components/ImagePicker'
import { useConfirm } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

const emptyForm = { name: '', bio: '', experience_years: 0, photoFile: null }

export default function AdminTeachersPage() {
  const confirm = useConfirm()
  const [items, setItems] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editId, setEditId] = useState(null)
  const [fileKey, setFileKey] = useState(0)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const editingTeacher = items.find((item) => item.id === editId) || null

  async function load() {
    setItems(await listTeachers())
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  function resetForm() {
    setForm(emptyForm)
    setEditId(null)
    setFileKey((key) => key + 1)
  }

  async function onSubmit(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    const payload = {
      name: form.name,
      bio: form.bio || null,
      experience_years: Number(form.experience_years) || 0,
    }
    try {
      if (editId) {
        await updateTeacher(editId, payload)
        if (form.photoFile) {
          await uploadTeacherPhoto(editId, form.photoFile)
        }
        setMessage('Преподаватель обновлён')
      } else {
        const created = await createTeacher(payload)
        if (form.photoFile) {
          await uploadTeacherPhoto(created.id, form.photoFile)
        }
        setMessage('Преподаватель создан')
      }
      resetForm()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  function startEdit(teacher) {
    setEditId(teacher.id)
    setForm({
      name: teacher.name || '',
      bio: teacher.bio || '',
      experience_years: teacher.experience_years || 0,
      photoFile: null,
    })
    setFileKey((key) => key + 1)
  }

  async function onDelete(id) {
    const ok = await confirm({
      message: 'Удалить преподавателя?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteTeacher(id)
      if (editId === id) resetForm()
      await load()
      setMessage('Преподаватель удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeletePhoto() {
    if (!editId) {
      setForm((f) => ({ ...f, photoFile: null }))
      setFileKey((key) => key + 1)
      return
    }
    if (!form.photoFile && !editingTeacher?.photo_path) return
    if (form.photoFile) {
      setForm((f) => ({ ...f, photoFile: null }))
      setFileKey((key) => key + 1)
      return
    }
    const ok = await confirm({
      message: 'Удалить аватар преподавателя?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteTeacherPhoto(editId)
      await load()
      setForm((f) => ({ ...f, photoFile: null }))
      setFileKey((key) => key + 1)
      setMessage('Аватар удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Преподаватели</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <form className={`${styles.panel} ${styles.form}`} onSubmit={onSubmit}>
        <h2>{editId ? `Редактирование #${editId}` : 'Новый преподаватель'}</h2>
        <div className={styles.formGrid}>
          <label>
            Имя
            <input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              required
            />
          </label>
          <label>
            Опыт (лет)
            <input
              type="number"
              min="0"
              value={form.experience_years}
              onChange={(e) => setForm((f) => ({ ...f, experience_years: e.target.value }))}
            />
          </label>
          <label className={styles.full}>
            Биография
            <textarea
              value={form.bio}
              onChange={(e) => setForm((f) => ({ ...f, bio: e.target.value }))}
            />
          </label>
          <div className={styles.full}>
            <ImagePicker
              label="Аватар"
              fileKey={fileKey}
              file={form.photoFile}
              existingPath={!form.photoFile ? editingTeacher?.photo_path : null}
              onFileChange={(file) => setForm((f) => ({ ...f, photoFile: file }))}
              onRemove={form.photoFile || editingTeacher?.photo_path ? onDeletePhoto : undefined}
              round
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
              <th>Фото</th>
              <th>Имя</th>
              <th>Опыт</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
            {items.map((teacher) => (
              <tr key={teacher.id}>
                <td>{teacher.id}</td>
                <td>
                  {teacher.photo_path ? (
                    <img src={mediaUrl(teacher.photo_path)} alt="" width={48} height={48} style={{ objectFit: 'cover', borderRadius: 8 }} />
                  ) : (
                    '—'
                  )}
                </td>
                <td>{teacher.name}</td>
                <td>{teacher.experience_years}</td>
                <td>
                  <div className={styles.actions}>
                    <button type="button" className={styles.btnEdit} onClick={() => startEdit(teacher)}>
                      Изменить
                    </button>
                    <button type="button" className={styles.btnDanger} onClick={() => onDelete(teacher.id)}>
                      Удалить
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!items.length && <p className={styles.muted}>Преподавателей нет</p>}
      </div>
    </section>
  )
}
