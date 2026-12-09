import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useCart } from '../contexts/CartContext'
import styles from './Header.module.css'

export default function Header() {
  const { user, isAuth, logout } = useAuth()
  const { count } = useCart()
  const [open, setOpen] = useState(false)

  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <Link to="/" className={styles.brand} onClick={() => setOpen(false)}>
          <span className={styles.logo}>L</span>
          <span>learn it</span>
        </Link>

        <nav className={`${styles.nav} ${open ? styles.navOpen : ''}`}>
          <NavLink
            to="/courses"
            className={({ isActive }) => (isActive ? styles.navActive : undefined)}
            onClick={() => setOpen(false)}
          >
            Каталог курсов
          </NavLink>
          <NavLink
            to="/teachers"
            className={({ isActive }) => (isActive ? styles.navActive : undefined)}
            onClick={() => setOpen(false)}
          >
            Преподаватели
          </NavLink>
          {isAuth && (
            <NavLink
              to="/me"
              className={({ isActive }) => (isActive ? styles.navActive : undefined)}
              onClick={() => setOpen(false)}
            >
              Моё обучение
            </NavLink>
          )}
          {user?.role === 'admin' && (
            <NavLink
              to="/admin"
              className={({ isActive }) => (isActive ? styles.navActive : undefined)}
              onClick={() => setOpen(false)}
            >
              Админка
            </NavLink>
          )}
        </nav>

        <div className={styles.actions}>
          <button
            type="button"
            className={styles.menuBtn}
            aria-label="Меню"
            onClick={() => setOpen((v) => !v)}
          >
            ☰
          </button>

          {isAuth ? (
            <>
              <Link to="/cart" className={styles.cartBadge} aria-label="Корзина">
                🛒
                {count > 0 && <span className={styles.badge}>{count}</span>}
              </Link>
              <Link to="/favorites" className={styles.iconBtn} aria-label="Избранное" title="Избранное">
                ★
              </Link>
              <Link to="/profile" className={styles.userMenu} aria-label="Профиль">
                <span className={styles.avatar}>
                  {(user?.first_name || 'U').slice(0, 1).toUpperCase()}
                </span>
                <span>{user?.first_name}</span>
              </Link>
              <button type="button" className={styles.loginBtn} onClick={logout}>
                Выйти
              </button>
            </>
          ) : (
            <Link to="/login" className={styles.loginBtn}>Войти</Link>
          )}
        </div>
      </div>
    </header>
  )
}
