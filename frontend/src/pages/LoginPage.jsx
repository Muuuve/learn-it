import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import styles from './AuthPages.module.css'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ login: '', password: '' })
  const [error, setError] = useState('')

  async function onSubmit(event) {
    event.preventDefault()
    setError('')
    try {
      await login(form)
      navigate(location.state?.from || '/me')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={`container ${styles.page}`}>
      <form className={styles.card} onSubmit={onSubmit}>
        <h1>Вход</h1>
        <label>
          Логин
          <input
            value={form.login}
            onChange={(e) => setForm((f) => ({ ...f, login: e.target.value }))}
            required
            minLength={3}
          />
        </label>
        <label>
          Пароль
          <input
            type="password"
            value={form.password}
            onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
            required
            minLength={6}
          />
        </label>
        {error && <p className={styles.error}>{error}</p>}
        <button type="submit">Войти</button>
        <p className={styles.alt}>
          Нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
        </p>
      </form>
    </section>
  )
}
