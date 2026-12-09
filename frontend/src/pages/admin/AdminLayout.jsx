import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../../contexts/AuthContext'
import styles from './AdminLayout.module.css'

const LINKS = [
  { to: '/admin/users', label: 'Пользователи' },
  { to: '/admin/courses', label: 'Курсы' },
  { to: '/admin/home-courses', label: 'Главная' },
  { to: '/admin/teachers', label: 'Преподаватели' },
  { to: '/admin/categories', label: 'Категории' },
  { to: '/admin/orders', label: 'Заказы' },
  { to: '/admin/reviews', label: 'Отзывы' },
]

export default function AdminLayout() {
  const { logout } = useAuth()

  return (
    <div className={styles.shell}>
      <div className={styles.top}>
        <Link to="/admin" className={styles.brand}>
          <span className={styles.brandMark}>A</span>
          <span>Админка learn it</span>
        </Link>
        <div className={styles.topLinks}>
          <Link to="/">На сайт</Link>
          <button type="button" onClick={logout}>Выйти</button>
        </div>
      </div>

      <div className={styles.body}>
        <aside className={styles.sidebar}>
          {LINKS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => (isActive ? `${styles.navLink} ${styles.navLinkActive}` : styles.navLink)}
            >
              {item.label}
            </NavLink>
          ))}
        </aside>
        <div className={styles.content}>
          <Outlet />
        </div>
      </div>
    </div>
  )
}
