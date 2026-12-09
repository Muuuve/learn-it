import styles from './SearchField.module.css'

export default function SearchField({
  value,
  onChange,
  onSubmit,
  placeholder = 'Поиск',
  ariaLabel = 'Поиск',
}) {
  function handleSubmit(event) {
    event.preventDefault()
    onSubmit?.(value)
  }

  return (
    <form className={styles.search} onSubmit={handleSubmit}>
      <span aria-hidden="true">⌕</span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        aria-label={ariaLabel}
      />
    </form>
  )
}
