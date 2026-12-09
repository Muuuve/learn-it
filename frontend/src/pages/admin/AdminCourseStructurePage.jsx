import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  createLesson,
  createMaterial,
  createModule,
  deleteLesson,
  deleteMaterial,
  deleteModule,
  getAdminCourse,
} from '../../api/admin'
import { useConfirm } from '../../contexts/ConfirmContext'
import shared from './adminShared.module.css'
import styles from './AdminCourseStructurePage.module.css'

const MATERIAL_TYPES = [
  { value: 'text', label: 'Текст' },
  { value: 'test', label: 'Тест (JSON)' },
  { value: 'document', label: 'Документ' },
]

const MATERIAL_LABELS = {
  text: 'Текст',
  test: 'Тест',
  document: 'Документ',
}

export default function AdminCourseStructurePage() {
  const { id } = useParams()
  const confirm = useConfirm()
  const [course, setCourse] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [activeModuleId, setActiveModuleId] = useState(null)
  const [openLessonId, setOpenLessonId] = useState(null)
  const [moduleForm, setModuleForm] = useState({ title: '', order_index: 0 })
  const [lessonForm, setLessonForm] = useState({
    title: '',
    duration_min: 10,
    order_index: 1,
    is_free_preview: false,
  })
  const [materialForm, setMaterialForm] = useState({
    type: 'text',
    content: '',
    order_index: 0,
    file: null,
  })

  async function load(preferredModuleId) {
    const data = await getAdminCourse(id)
    setCourse(data)
    const modules = [...(data.modules || [])].sort((a, b) => a.order_index - b.order_index)
    const nextId = preferredModuleId
      && modules.some((item) => item.id === preferredModuleId)
      ? preferredModuleId
      : (modules[0]?.id ?? null)
    setActiveModuleId(nextId)
    return data
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  const modules = useMemo(
    () => [...(course?.modules || [])].sort((a, b) => a.order_index - b.order_index),
    [course],
  )

  const activeModule = modules.find((item) => item.id === activeModuleId) || null
  const lessons = useMemo(
    () => [...(activeModule?.lessons || [])].sort((a, b) => a.order_index - b.order_index),
    [activeModule],
  )

  function selectModule(moduleId) {
    setActiveModuleId(moduleId)
    setOpenLessonId(null)
    setMessage('')
  }

  async function onAddModule(event) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      const created = await createModule(id, {
        title: moduleForm.title,
        order_index: Number(moduleForm.order_index) || 0,
      })
      setModuleForm({ title: '', order_index: 0 })
      await load(created.id)
      setMessage('Модуль добавлен')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onAddLesson(event) {
    event.preventDefault()
    if (!activeModule) return
    setError('')
    setMessage('')
    try {
      const created = await createLesson(activeModule.id, {
        title: lessonForm.title,
        duration_min: Number(lessonForm.duration_min) || 0,
        order_index: Math.max(1, Number(lessonForm.order_index) || 1),
        is_free_preview: Boolean(lessonForm.is_free_preview),
      })
      setLessonForm({
        title: '',
        duration_min: 10,
        order_index: 1,
        is_free_preview: false,
      })
      await load(activeModule.id)
      setOpenLessonId(created.id)
      setMessage('Урок добавлен')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onAddMaterial(event, lessonId) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      await createMaterial(lessonId, {
        type: materialForm.type,
        content: materialForm.content,
        order_index: Number(materialForm.order_index) || 0,
        file: materialForm.file,
      })
      setMaterialForm({
        type: 'text',
        content: '',
        order_index: 0,
        file: null,
      })
      await load(activeModuleId)
      setOpenLessonId(lessonId)
      setMessage('Материал добавлен')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeleteModule(moduleId) {
    const ok = await confirm({
      message: 'Удалить модуль со всеми уроками?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    try {
      await deleteModule(moduleId)
      await load()
      setMessage('Модуль удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeleteLesson(lessonId) {
    const ok = await confirm({
      message: 'Удалить урок?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    try {
      await deleteLesson(lessonId)
      await load(activeModuleId)
      if (openLessonId === lessonId) setOpenLessonId(null)
      setMessage('Урок удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  async function onDeleteMaterial(materialId) {
    const ok = await confirm({
      message: 'Удалить материал?',
      confirmLabel: 'Удалить',
      danger: true,
    })
    if (!ok) return
    setError('')
    try {
      await deleteMaterial(materialId)
      await load(activeModuleId)
      setMessage('Материал удалён')
    } catch (err) {
      setError(err.message)
    }
  }

  if (!course && !error) return <div className={shared.page}>Загрузка…</div>
  if (error && !course) {
    return (
      <div className={shared.page}>
        <p className={shared.error}>{error}</p>
      </div>
    )
  }

  const needsFile = materialForm.type === 'document'

  return (
    <section className={shared.page}>
      <div className={shared.rowBetween}>
        <h1>Структура: {course.title}</h1>
        <Link className={shared.btnGhost} to="/admin/courses">← К курсам</Link>
      </div>
      {message && <p className={shared.ok}>{message}</p>}
      {error && <p className={shared.error}>{error}</p>}

      <form className={`${shared.panel} ${shared.form}`} onSubmit={onAddModule}>
        <h2>Добавить модуль</h2>
        <div className={shared.formGrid}>
          <label>
            Название
            <input
              value={moduleForm.title}
              onChange={(e) => setModuleForm((f) => ({ ...f, title: e.target.value }))}
              required
            />
          </label>
          <label>
            Порядок
            <input
              type="number"
              value={moduleForm.order_index}
              onChange={(e) => setModuleForm((f) => ({ ...f, order_index: e.target.value }))}
            />
          </label>
        </div>
        <button type="submit" className={shared.btn}>Добавить модуль</button>
      </form>

      {modules.length > 0 && (
        <div className={shared.panel}>
          <h2>Перейти к модулю</h2>
          <div className={styles.chips}>
            {modules.map((module) => (
              <button
                key={module.id}
                type="button"
                className={module.id === activeModuleId ? styles.chipActive : styles.chip}
                onClick={() => selectModule(module.id)}
                title={module.title}
              >
                {module.order_index}
              </button>
            ))}
          </div>
        </div>
      )}

      {!modules.length && (
        <div className={shared.panel}>
          <p className={styles.empty}>Пока нет модулей — добавьте первый выше</p>
        </div>
      )}

      {activeModule && (
        <div className={styles.moduleCard}>
          <div className={styles.moduleHeader}>
            <div>
              <h2>Модуль №{activeModule.order_index}: {activeModule.title}</h2>
              <p className={styles.moduleMeta}>
                {lessons.length} {
                  lessons.length === 1 ? 'урок' : lessons.length >= 2 && lessons.length <= 4 ? 'урока' : 'уроков'
                }
              </p>
            </div>
            <button
              type="button"
              className={shared.btnDanger}
              onClick={() => onDeleteModule(activeModule.id)}
            >
              Удалить модуль
            </button>
          </div>

          <div className={styles.moduleBody}>
            <h3 className={styles.sectionTitle}>Уроки модуля</h3>

            {!lessons.length && (
              <p className={styles.empty}>В этом модуле пока нет уроков</p>
            )}

            <div className={styles.lessonList}>
              {lessons.map((lesson) => {
                const isOpen = openLessonId === lesson.id
                const materials = [...(lesson.materials || [])].sort((a, b) => a.order_index - b.order_index)
                return (
                  <div key={lesson.id} className={styles.lessonCard}>
                    <button
                      type="button"
                      className={styles.lessonToggle}
                      onClick={() => setOpenLessonId(isOpen ? null : lesson.id)}
                    >
                      <div>
                        <strong>Урок {lesson.order_index}. {lesson.title}</strong>
                        <span className={shared.muted}>
                          {lesson.duration_min} мин
                          {lesson.is_free_preview ? ' · бесплатный предпросмотр' : ''}
                          {' · '}
                          {materials.length} мат.
                        </span>
                      </div>
                      <span className={shared.badge}>{isOpen ? 'Свернуть' : 'Открыть'}</span>
                    </button>

                    {isOpen && (
                      <div className={styles.lessonBody}>
                        <div className={shared.rowBetween}>
                          <h3 className={styles.sectionTitle}>Материалы урока</h3>
                          <button
                            type="button"
                            className={shared.btnDanger}
                            onClick={() => onDeleteLesson(lesson.id)}
                          >
                            Удалить урок
                          </button>
                        </div>

                        <div className={styles.materials}>
                          {materials.map((material) => (
                            <div key={material.id} className={styles.materialRow}>
                              <span>
                                <span className={shared.badge}>
                                  {MATERIAL_LABELS[material.type] || material.type}
                                </span>
                                {' '}
                                {material.original_name
                                  || (material.content
                                    ? `${String(material.content).slice(0, 70)}${String(material.content).length > 70 ? '…' : ''}`
                                    : `материал #${material.id}`)}
                              </span>
                              <button
                                type="button"
                                className={shared.btnDanger}
                                onClick={() => onDeleteMaterial(material.id)}
                              >
                                Удалить
                              </button>
                            </div>
                          ))}
                          {!materials.length && (
                            <p className={styles.empty}>Материалов пока нет</p>
                          )}
                        </div>

                        <form
                          className={styles.addBlock}
                          onSubmit={(e) => onAddMaterial(e, lesson.id)}
                        >
                          <h3>Добавить материал</h3>
                          <div className={shared.formGrid}>
                            <label>
                              Тип
                              <select
                                value={materialForm.type}
                                onChange={(e) => setMaterialForm((f) => ({ ...f, type: e.target.value }))}
                              >
                                {MATERIAL_TYPES.map((item) => (
                                  <option key={item.value} value={item.value}>{item.label}</option>
                                ))}
                              </select>
                            </label>
                            <label>
                              Порядок
                              <input
                                type="number"
                                value={materialForm.order_index}
                                onChange={(e) => setMaterialForm((f) => ({ ...f, order_index: e.target.value }))}
                              />
                            </label>
                            {!needsFile && (
                              <label className={shared.full}>
                                Содержимое
                                <textarea
                                  value={materialForm.content}
                                  onChange={(e) => setMaterialForm((f) => ({ ...f, content: e.target.value }))}
                                  placeholder={materialForm.type === 'test' ? '{"questions":[...]}' : 'Текст материала'}
                                  required
                                />
                              </label>
                            )}
                            {needsFile && (
                              <label className={shared.full}>
                                Файл (текст, PDF, презентация, Word…)
                                <input
                                  type="file"
                                  required
                                  accept=".txt,.pdf,.doc,.docx,.ppt,.pptx,.odt,.odp,.rtf,text/*,application/pdf,application/msword,application/vnd.*"
                                  onChange={(e) => setMaterialForm((f) => ({
                                    ...f,
                                    file: e.target.files?.[0] || null,
                                  }))}
                                />
                              </label>
                            )}
                          </div>
                          <button type="submit" className={shared.btn}>Добавить материал</button>
                        </form>
                      </div>
                    )}
                  </div>
                )
              })}
            </div>

            <form className={styles.addBlock} onSubmit={onAddLesson}>
              <h3>Новый урок в этом модуле</h3>
              <div className={shared.formGrid}>
                <label>
                  Название
                  <input
                    value={lessonForm.title}
                    onChange={(e) => setLessonForm((f) => ({ ...f, title: e.target.value }))}
                    required
                  />
                </label>
                <label>
                  Длительность (мин)
                  <input
                    type="number"
                    min="0"
                    value={lessonForm.duration_min}
                    onChange={(e) => setLessonForm((f) => ({ ...f, duration_min: e.target.value }))}
                  />
                </label>
                <label>
                  Порядок
                  <input
                    type="number"
                    min="1"
                    value={lessonForm.order_index}
                    onChange={(e) => setLessonForm((f) => ({ ...f, order_index: e.target.value }))}
                  />
                </label>
                <label>
                  <span>Бесплатный предпросмотр</span>
                  <input
                    type="checkbox"
                    checked={lessonForm.is_free_preview}
                    onChange={(e) => setLessonForm((f) => ({ ...f, is_free_preview: e.target.checked }))}
                  />
                </label>
              </div>
              <button type="submit" className={shared.btn}>Добавить урок</button>
            </form>
          </div>
        </div>
      )}
    </section>
  )
}
