import { useEffect, useState } from 'react'
import { changePassword, updateMe } from '../api/auth'
import { useAuth } from '../contexts/AuthContext'
import styles from './ProfilePage.module.css'

export default function ProfilePage() {
  const { user, setUser, refresh } = useAuth()
  const [profile, setProfile] = useState({
    first_name: user?.first_name || '',
    last_name: user?.last_name || '',
  })
  const [passwordForm, setPasswordForm] = useState({
    old_password: '',
    new_password: '',
    new_password_confirm: '',
  })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    setProfile({
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
    })
  }, [user])

  async function saveProfile(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      const updated = await updateMe(profile)
      setUser(updated)
      setMessage('Профиль обновлён')
    } catch (err) {
      setError(err.message)
    }
  }

  async function savePassword(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      await changePassword(passwordForm)
      setPasswordForm({ old_password: '', new_password: '', new_password_confirm: '' })
      setMessage('Пароль изменён')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={`container page ${styles.page}`}>
      <h1>Профиль</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <div className={styles.profileBlock}>
        <form className={styles.section} onSubmit={saveProfile}>
          <h2>Личные данные</h2>
          <p className={styles.muted}>Логин: {user?.login}</p>
          <label>
            Имя
            <input
              value={profile.first_name}
              onChange={(e) => setProfile((p) => ({ ...p, first_name: e.target.value }))}
              required
            />
          </label>
          <label>
            Фамилия
            <input
              value={profile.last_name}
              onChange={(e) => setProfile((p) => ({ ...p, last_name: e.target.value }))}
              required
            />
          </label>
          <button type="submit">Сохранить</button>
        </form>

        <div className={styles.divider} />

        <form className={styles.section} onSubmit={savePassword}>
          <h2>Смена пароля</h2>
          <label>
            Старый пароль
            <input
              type="password"
              value={passwordForm.old_password}
              onChange={(e) => setPasswordForm((p) => ({ ...p, old_password: e.target.value }))}
              required
            />
          </label>
          <label>
            Новый пароль
            <input
              type="password"
              value={passwordForm.new_password}
              onChange={(e) => setPasswordForm((p) => ({ ...p, new_password: e.target.value }))}
              required
              minLength={6}
            />
          </label>
          <label>
            Подтвердите новый пароль
            <input
              type="password"
              value={passwordForm.new_password_confirm}
              onChange={(e) => setPasswordForm((p) => ({ ...p, new_password_confirm: e.target.value }))}
              required
              minLength={6}
            />
          </label>
          <button type="submit">Сменить пароль</button>
        </form>
      </div>
    </section>
  )
}
