import { useEffect, useState } from 'react'
import { listUsers, resetUserPassword, setUserActive, setUserRole } from '../../api/admin'
import { useAuth } from '../../contexts/AuthContext'
import { useConfirm, usePrompt } from '../../contexts/ConfirmContext'
import styles from './adminShared.module.css'

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth()
  const confirm = useConfirm()
  const prompt = usePrompt()
  const [users, setUsers] = useState([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function load() {
    const data = await listUsers()
    setUsers(data)
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [])

  async function onRole(userId, role) {
    setError('')
    setMessage('')
    try {
      const updated = await setUserRole(userId, role)
      setUsers((prev) => prev.map((item) => (item.id === userId ? updated : item)))
      setMessage('Роль обновлена')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onBlock(userId) {
    if (Number(currentUser?.id) === Number(userId)) {
      setError('Нельзя заблокировать свой аккаунт')
      return
    }
    const ok = await confirm({
      message: 'Заблокировать этого пользователя?',
      confirmLabel: 'Заблокировать',
      danger: true,
    })
    if (!ok) return
    setError('')
    setMessage('')
    try {
      const updated = await setUserActive(userId, false)
      setUsers((prev) => prev.map((item) => (item.id === userId ? updated : item)))
      setMessage('Пользователь заблокирован')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onUnblock(userId) {
    setError('')
    setMessage('')
    try {
      const updated = await setUserActive(userId, true)
      setUsers((prev) => prev.map((item) => (item.id === userId ? updated : item)))
      setMessage('Пользователь разблокирован')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onResetPassword(userId) {
    const password = await prompt({
      title: 'Сброс пароля',
      message: 'Введите новый пароль для пользователя.',
      label: 'Новый пароль',
      inputType: 'password',
      minLength: 6,
      errorMessage: 'Пароль должен быть не короче 6 символов',
      confirmLabel: 'Сохранить',
    })
    if (!password) return
    setError('')
    setMessage('')
    try {
      await resetUserPassword(userId, password)
      setMessage('Пароль сброшен')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className={styles.page}>
      <h1>Пользователи</h1>
      {message && <p className={styles.ok}>{message}</p>}
      {error && <p className={styles.error}>{error}</p>}

      <div className={`${styles.panel} ${styles.tableWrap}`}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Логин</th>
              <th>Имя</th>
              <th>Роль</th>
              <th>Статус</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id}>
                <td>{user.id}</td>
                <td>{user.login}</td>
                <td>{user.first_name} {user.last_name}</td>
                <td>
                  <select
                    value={user.role}
                    onChange={(e) => onRole(user.id, e.target.value)}
                  >
                    <option value="user">user</option>
                    <option value="admin">admin</option>
                  </select>
                </td>
                <td>{user.is_active ? 'активен' : 'заблокирован'}</td>
                <td>
                  <div className={styles.actions}>
                    {Number(currentUser?.id) !== Number(user.id) && (
                      user.is_active ? (
                        <button
                          type="button"
                          className={styles.btnDanger}
                          onClick={() => onBlock(user.id)}
                        >
                          Заблокировать
                        </button>
                      ) : (
                        <button
                          type="button"
                          className={styles.btnSuccess}
                          onClick={() => onUnblock(user.id)}
                        >
                          Разблокировать
                        </button>
                      )
                    )}
                    <button
                      type="button"
                      className={styles.btnEdit}
                      onClick={() => onResetPassword(user.id)}
                    >
                      Сбросить пароль
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!users.length && <p className={styles.muted}>Пользователей нет</p>}
      </div>
    </section>
  )
}
