import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { listCategories, listCourses } from '../api/courses'
import CourseCard from '../components/CourseCard'
import SearchField from '../components/SearchField'
import { pluralPhrase } from '../utils/plural'
import styles from './CatalogPage.module.css'

const SORTS = [
  { value: 'popularity', label: 'По популярности' },
  { value: 'price', label: 'По цене' },
  { value: 'rating', label: 'По рейтингу' },
]

export default function CatalogPage() {
  const [params, setParams] = useSearchParams()
  const [categories, setCategories] = useState([])
  const [courses, setCourses] = useState([])
  const [error, setError] = useState('')
  const [searchDraft, setSearchDraft] = useState(params.get('q') || '')
  const [draft, setDraft] = useState({
    category_id: params.get('category_id') || '',
    min_price: params.get('min_price') || '',
    max_price: params.get('max_price') || '',
    free_only: params.get('free_only') === 'true',
  })

  const sort = params.get('sort') || ''
  const order = params.get('order') === 'asc' ? 'asc' : 'desc'
  const queryKey = useMemo(() => params.toString(), [params])

  useEffect(() => {
    listCategories().then(setCategories).catch(() => setCategories([]))
  }, [])

  useEffect(() => {
    setSearchDraft(params.get('q') || '')
  }, [params])

  useEffect(() => {
    setError('')
    const filters = {
      q: params.get('q') || undefined,
      category_id: params.get('category_id') || undefined,
      min_price: params.get('min_price') || undefined,
      max_price: params.get('max_price') || undefined,
      free_only: params.get('free_only') === 'true' ? true : undefined,
      sort: sort || undefined,
      order: sort ? order : undefined,
    }
    listCourses(filters)
      .then(setCourses)
      .catch((err) => setError(err.message))
  }, [queryKey, params, sort, order])

  function updateParams(patch, { replaceSearch = false } = {}) {
    const next = replaceSearch ? new URLSearchParams() : new URLSearchParams(params)
    Object.entries(patch).forEach(([key, value]) => {
      if (value === '' || value === false || value === undefined || value === null) {
        next.delete(key)
      } else {
        next.set(key, String(value))
      }
    })
    setParams(next)
  }

  function applyFilters(event) {
    event.preventDefault()
    updateParams({
      category_id: draft.category_id,
      min_price: draft.min_price,
      max_price: draft.max_price,
      free_only: draft.free_only,
      q: searchDraft.trim(),
      sort: sort || undefined,
      order: sort ? order : undefined,
    }, { replaceSearch: true })
  }

  function resetFilters() {
    setDraft({
      category_id: '',
      min_price: '',
      max_price: '',
      free_only: false,
    })
    setSearchDraft('')
    setParams({})
  }

  function onSortClick(value) {
    // none → desc → asc → none
    if (sort !== value) {
      updateParams({ sort: value, order: 'desc' })
      return
    }
    if (order === 'desc') {
      updateParams({ sort: value, order: 'asc' })
      return
    }
    updateParams({ sort: undefined, order: undefined })
  }

  function onSearchSubmit(value) {
    updateParams({
      q: value.trim(),
      sort: sort || undefined,
      order: sort ? order : undefined,
    })
  }

  return (
    <section className={`container ${styles.page}`}>
      <aside className={styles.filters}>
        <h2>Фильтры</h2>
        <form onSubmit={applyFilters} className={styles.form}>
          <fieldset>
            <legend>Категория</legend>
            <label className={styles.check}>
              <input
                type="radio"
                name="category"
                checked={!draft.category_id}
                onChange={() => setDraft((d) => ({ ...d, category_id: '' }))}
              />
              Все категории
            </label>
            {categories.map((cat) => (
              <label key={cat.id} className={styles.check}>
                <input
                  type="radio"
                  name="category"
                  checked={String(draft.category_id) === String(cat.id)}
                  onChange={() => setDraft((d) => ({ ...d, category_id: String(cat.id) }))}
                />
                {cat.name}
              </label>
            ))}
          </fieldset>

          <label>
            Цена от
            <input
              type="number"
              min="0"
              value={draft.min_price}
              onChange={(e) => setDraft((d) => ({ ...d, min_price: e.target.value }))}
            />
          </label>
          <label>
            Цена до
            <input
              type="number"
              min="0"
              value={draft.max_price}
              onChange={(e) => setDraft((d) => ({ ...d, max_price: e.target.value }))}
            />
          </label>
          <label className={styles.check}>
            <input
              type="checkbox"
              checked={draft.free_only}
              onChange={(e) => setDraft((d) => ({ ...d, free_only: e.target.checked }))}
            />
            Только бесплатные
          </label>

          <button type="submit" className={styles.apply}>Применить</button>
          <button type="button" className={styles.reset} onClick={resetFilters}>Сбросить</button>
        </form>
      </aside>

      <div className={styles.content}>
        <div className={styles.toolbar}>
          <h1>{pluralPhrase(courses.length, ['курс', 'курса', 'курсов'])}</h1>
          <div className={styles.toolbarRight}>
            <div className={styles.sorts}>
              {SORTS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={sort === item.value ? styles.sortActive : styles.sort}
                  onClick={() => onSortClick(item.value)}
                  aria-pressed={sort === item.value}
                  title={
                    sort !== item.value
                      ? 'Включить сортировку'
                      : order === 'desc'
                        ? 'По убыванию, нажмите ещё раз для возрастания'
                        : 'По возрастанию, нажмите ещё раз чтобы сбросить'
                  }
                >
                  {item.label}
                  {sort === item.value && (
                    <span className={styles.orderMark} aria-hidden="true">
                      {order === 'asc' ? '↑' : '↓'}
                    </span>
                  )}
                </button>
              ))}
            </div>
            <SearchField
              value={searchDraft}
              onChange={setSearchDraft}
              onSubmit={onSearchSubmit}
              placeholder="Найти курс"
              ariaLabel="Поиск курса"
            />
          </div>
        </div>

        {error && <p className={styles.error}>{error}</p>}
        <div className={styles.grid}>
          {courses.map((course, index) => (
            <CourseCard key={course.id} course={course} index={index} />
          ))}
        </div>
      </div>
    </section>
  )
}
