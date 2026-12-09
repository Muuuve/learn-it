import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function ProtectedRoute({ children }) {
  const { isAuth, loading } = useAuth()
  const location = useLocation()

  if (loading) return <div className="container page">Загрузка…</div>
  if (!isAuth) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}
