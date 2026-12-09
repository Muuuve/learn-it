import { useEffect, useState } from 'react'
import { createCategory, deleteCategory } from '../../api/admin'
import { listCategories } from '../../api/courses'
import { useConfirm } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

export default function AdminCategoriesPage() {
  const confirm = useConfirm()
  const [items, setItems] = useState([])
  const [form, setForm] = useState({ name: '', slug: '' })
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function load() {
    setItems(await listCategories())
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  async function onCreate(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      await createCategory(form)
      setForm({ name: '', slug: '' })
      await load()
      setMessage('Категория создана')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDelete(id) {
    const ok = await confirm({
      message: 'Удалить категорию?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      await deleteCategory(id)
      await load()
      setMessage('Категория удалена')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Категории</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <form className={`${styles.panel} ${styles.form}`} onSubmit={onCreate}>
        <h2>Новая категория</h2>
        <div className={styles.formGrid}>
          <label>
            Название
            <input
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              required
            />
          </label>
          <label>
            Slug
            <input
              value={form.slug}
              onChange={(e) => setForm((f) => ({ ...f, slug: e.target.value }))}
              required
            />
          </label>
        </div>
        <button type="submit" className={styles.btn}>Создать</button>
      </form>

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Название</th>
              <th>Slug</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td>{item.id}</td>
                <td>{item.name}</td>
                <td>{item.slug}</td>
                <td>
                  <button type="button" className={styles.btnDanger} onClick={() => onDelete(item.id)}>
                    Удалить
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!items.length && <p className={styles.muted}>Категорий нет</p>}
      </div>
    </section>
  )
}
