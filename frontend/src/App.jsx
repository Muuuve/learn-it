import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AdminRoute from './components/AdminRoute'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import { AuthProvider } from './contexts/AuthContext'
import { CartProvider } from './contexts/CartContext'
import { ConfirmProvider } from './contexts/ConfirmContext'
import CartPage from './pages/CartPage'
import CatalogPage from './pages/CatalogPage'
import CoursePage from './pages/CoursePage'
import FavoritesPage from './pages/FavoritesPage'
import HomePage from './pages/HomePage'
import LearnPage from './pages/LearnPage'
import LoginPage from './pages/LoginPage'
import MyLearningPage from './pages/MyLearningPage'
import ProfilePage from './pages/ProfilePage'
import RegisterPage from './pages/RegisterPage'
import TeacherPage from './pages/TeacherPage'
import TeachersPage from './pages/TeachersPage'
import AdminLayout from './pages/admin/AdminLayout'
import AdminCategoriesPage from './pages/admin/AdminCategoriesPage'
import AdminCourseStructurePage from './pages/admin/AdminCourseStructurePage'
import AdminCoursesPage from './pages/admin/AdminCoursesPage'
import AdminHomeCoursesPage from './pages/admin/AdminHomeCoursesPage'
import AdminOrdersPage from './pages/admin/AdminOrdersPage'
import AdminReviewsPage from './pages/admin/AdminReviewsPage'
import AdminTeachersPage from './pages/admin/AdminTeachersPage'
import AdminUsersPage from './pages/admin/AdminUsersPage'

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <ConfirmProvider>
          <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<HomePage />} />
              <Route path="courses" element={<CatalogPage />} />
              <Route path="courses/:id" element={<CoursePage />} />
              <Route path="teachers" element={<TeachersPage />} />
              <Route path="teachers/:id" element={<TeacherPage />} />
              <Route path="login" element={<LoginPage />} />
              <Route path="register" element={<RegisterPage />} />
              <Route
                path="cart"
                element={(
                  <ProtectedRoute>
                    <CartPage />
                  </ProtectedRoute>
                )}
              />
              <Route
                path="me"
                element={(
                  <ProtectedRoute>
                    <MyLearningPage />
                  </ProtectedRoute>
                )}
              />
              <Route
                path="profile"
                element={(
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                )}
              />
              <Route
                path="favorites"
                element={(
                  <ProtectedRoute>
                    <FavoritesPage />
                  </ProtectedRoute>
                )}
              />
              <Route
                path="learn/:courseId"
                element={(
                  <ProtectedRoute>
                    <LearnPage />
                  </ProtectedRoute>
                )}
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>

            <Route
              path="admin"
              element={(
                <AdminRoute>
                  <AdminLayout />
                </AdminRoute>
              )}
            >
              <Route index element={<Navigate to="courses" replace />} />
              <Route path="users" element={<AdminUsersPage />} />
              <Route path="courses" element={<AdminCoursesPage />} />
              <Route path="courses/:id" element={<AdminCourseStructurePage />} />
              <Route path="home-courses" element={<AdminHomeCoursesPage />} />
              <Route path="teachers" element={<AdminTeachersPage />} />
              <Route path="categories" element={<AdminCategoriesPage />} />
              <Route path="orders" element={<AdminOrdersPage />} />
              <Route path="reviews" element={<AdminReviewsPage />} />
            </Route>
          </Routes>
          </BrowserRouter>
        </ConfirmProvider>
      </CartProvider>
    </AuthProvider>
  )
}
