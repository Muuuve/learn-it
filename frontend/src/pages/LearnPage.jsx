import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { mediaUrl } from '../api/client'
import {
  completeLesson,
  completeMaterial,
  learnCourse,
  submitTest,
} from '../api/learning'
import TestPlayer from '../components/TestPlayer'
import { pluralize } from '../utils/plural'
import styles from './LearnPage.module.css'

const MATERIAL_LABELS = {
  text: 'Текст',
  document: 'Документ',
  test: 'Тест',
}

export default function LearnPage() {
  const { courseId } = useParams()
  const [data, setData] = useState(null)
  const [activeLessonId, setActiveLessonId] = useState(null)
  const [activeMaterialId, setActiveMaterialId] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load(preferredLessonId, preferredMaterialId) {
    const payload = await learnCourse(courseId)
    setData(payload)
    const flat = payload.modules.flatMap((module) => module.lessons)
    const lessonId = preferredLessonId || activeLessonId || flat[0]?.id || null
    setActiveLessonId(lessonId)
    const lesson = flat.find((item) => item.id === lessonId)
    const materialId = preferredMaterialId
      || (lesson?.materials?.some((item) => item.id === activeMaterialId) ? activeMaterialId : null)
      || lesson?.materials?.[0]?.id
      || null
    setActiveMaterialId(materialId)
    return payload
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [courseId])

  const lessons = useMemo(
    () => data?.modules?.flatMap((module) => module.lessons.map((lesson) => ({ ...lesson, module }))) || [],
    [data],
  )

  const activeLesson = lessons.find((lesson) => lesson.id === activeLessonId) || null
  const materials = activeLesson?.materials || []
  const activeMaterial = materials.find((item) => item.id === activeMaterialId) || materials[0] || null
  const lessonIndex = lessons.findIndex((lesson) => lesson.id === activeLessonId)
  const materialDone = Boolean(activeMaterial?.is_completed)
  const allMaterialsDone = materials.length === 0 || materials.every((item) => item.is_completed)
  const lessonDone = Boolean(activeLesson?.is_completed)

  function selectLesson(lessonId) {
    const lesson = lessons.find((item) => item.id === lessonId)
    setActiveLessonId(lessonId)
    setActiveMaterialId(lesson?.materials?.[0]?.id || null)
    setError('')
  }

  function goAdjacentLesson(delta) {
    const next = lessons[lessonIndex + delta]
    if (next) selectLesson(next.id)
  }

  async function onMarkMaterial() {
    if (!activeMaterial || activeMaterial.type === 'test' || materialDone) return
    setBusy(true)
    setError('')
    try {
      const progress = await completeMaterial(activeMaterial.id)
      setData((prev) => applyProgress(prev, progress))
      const nextIncomplete = materials.find(
        (item) => item.id !== activeMaterial.id && !progress.completed_material_ids.includes(item.id),
      )
      if (nextIncomplete) setActiveMaterialId(nextIncomplete.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function onSubmitTest(answers) {
    const result = await submitTest(activeMaterial.id, answers)
    setData((prev) => applyProgress(prev, result.progress))
    return result
  }

  async function onCompleteLesson() {
    if (!activeLesson || !allMaterialsDone || lessonDone) return
    setBusy(true)
    setError('')
    try {
      const progress = await completeLesson(activeLesson.id)
      setData((prev) => applyProgress(prev, progress))
      const next = lessons[lessonIndex + 1]
      if (next) selectLesson(next.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (error && !data) {
    return (
      <div className="container page">
        <p>{error}</p>
        <Link to="/me">В личный кабинет</Link>
      </div>
    )
  }

  if (!data) return <div className="container page">Загрузка…</div>

  return (
    <section className={`container page ${styles.page}`}>
      <div className={styles.top}>
        <div>
          <h1>{data.course.title}</h1>
          <p>
            {data.progress.completed_lessons} из {data.progress.total_lessons}{' '}
            {pluralize(data.progress.total_lessons, ['урока', 'уроков', 'уроков'])} · {data.progress.percent}%
          </p>
        </div>
        <div className={styles.bar} aria-hidden="true">
          <span style={{ width: `${Number(data.progress.percent)}%` }} />
        </div>
      </div>

      <div className={styles.layout}>
        <aside className={styles.sidebar}>
          <h2>Содержание</h2>
          {data.modules.map((module) => (
            <div key={module.id} className={styles.module}>
              <h3>{module.title}</h3>
              <ul>
                {module.lessons.map((lesson) => {
                  const done = lesson.is_completed
                    || data.progress.completed_lesson_ids.includes(lesson.id)
                  return (
                    <li key={lesson.id}>
                      <button
                        type="button"
                        className={lesson.id === activeLessonId ? styles.lessonActive : styles.lesson}
                        onClick={() => selectLesson(lesson.id)}
                      >
                        {done ? '✓ ' : ''}{lesson.title}
                      </button>
                    </li>
                  )
                })}
              </ul>
            </div>
          ))}
        </aside>

        <div className={styles.content}>
          {activeLesson ? (
            <>
              <h2>{activeLesson.title}</h2>
              <div className={styles.tabs}>
                {materials.map((material) => (
                  <button
                    key={material.id}
                    type="button"
                    className={material.id === activeMaterial?.id ? styles.tabActive : styles.tab}
                    onClick={() => setActiveMaterialId(material.id)}
                  >
                    {material.is_completed ? '✓ ' : ''}
                    {MATERIAL_LABELS[material.type] || material.type}
                  </button>
                ))}
              </div>

              <div className={styles.material}>
                {!activeMaterial && <p>Материалы урока пока не добавлены</p>}
                {activeMaterial?.type === 'text' && (
                  <div className={styles.text}>{activeMaterial.content}</div>
                )}
                {activeMaterial?.type === 'test' && (
                  <TestPlayer
                    key={activeMaterial.id}
                    material={activeMaterial}
                    onSubmit={onSubmitTest}
                    disabled={busy}
                    completed={materialDone}
                  />
                )}
                {activeMaterial?.type === 'document' && (
                  <div className={styles.file}>
                    <p>{activeMaterial.original_name || MATERIAL_LABELS.document}</p>
                    {activeMaterial.file_path && (
                      <a href={mediaUrl(activeMaterial.file_path)} target="_blank" rel="noreferrer">
                        Открыть файл
                      </a>
                    )}
                    {!activeMaterial.file_path && (
                      <p className={styles.muted}>Файл ещё не загружен — отметьте материал как изученный после ознакомления с описанием урока.</p>
                    )}
                  </div>
                )}
              </div>

              <div className={styles.actions}>
                <button type="button" className={styles.ghost} disabled={lessonIndex <= 0} onClick={() => goAdjacentLesson(-1)}>
                  Предыдущий урок
                </button>

                {activeMaterial && activeMaterial.type !== 'test' && !materialDone && (
                  <button type="button" disabled={busy} onClick={onMarkMaterial}>
                    {busy ? 'Сохранение…' : 'Отметить изученным'}
                  </button>
                )}

                {allMaterialsDone && !lessonDone && (
                  <button type="button" disabled={busy} onClick={onCompleteLesson}>
                    {busy ? 'Сохранение…' : 'Завершить урок'}
                  </button>
                )}

                {lessonDone && (
                  <span className={styles.doneNote}>Урок завершён</span>
                )}

                <button
                  type="button"
                  className={styles.ghost}
                  disabled={lessonIndex < 0 || lessonIndex >= lessons.length - 1}
                  onClick={() => goAdjacentLesson(1)}
                >
                  Следующий урок
                </button>
              </div>

              {!allMaterialsDone && (
                <p className={styles.hint}>
                  Изучите все материалы и сдайте тесты, затем завершите урок
                </p>
              )}
            </>
          ) : (
            <p>Выберите урок</p>
          )}
          {error && <p className={styles.error}>{error}</p>}
        </div>
      </div>
    </section>
  )
}

function applyProgress(prev, progress) {
  if (!prev) return prev
  const doneMaterials = new Set(progress.completed_material_ids || [])
  const doneLessons = new Set(progress.completed_lesson_ids || [])
  return {
    ...prev,
    progress,
    modules: prev.modules.map((module) => ({
      ...module,
      lessons: module.lessons.map((lesson) => ({
        ...lesson,
        is_completed: doneLessons.has(lesson.id),
        materials: lesson.materials.map((material) => ({
          ...material,
          is_completed: doneMaterials.has(material.id),
        })),
      })),
    })),
  }
}
