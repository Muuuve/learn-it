import { useEffect, useId, useRef, useState } from 'react'
import styles from './ConfirmDialog.module.css'

export default function ConfirmDialog({
  title,
  message,
  confirmLabel = 'Подтвердить',
  cancelLabel = 'Отмена',
  danger = false,
  input = null,
  onConfirm,
  onCancel,
}) {
  const titleId = useId()
  const inputId = useId()
  const initialFocusRef = useRef(null)
  const [value, setValue] = useState('')
  const [fieldError, setFieldError] = useState('')

  useEffect(() => {
    initialFocusRef.current?.focus()

    function onKeyDown(event) {
      if (event.key === 'Escape') onCancel()
    }

    document.addEventListener('keydown', onKeyDown)
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = previousOverflow
    }
  }, [onCancel])

  function submit() {
    if (input) {
      const next = value.trim()
      const minLength = input.minLength ?? 0
      if (minLength && next.length < minLength) {
        setFieldError(input.errorMessage || `Минимум ${minLength} символов`)
        return
      }
      onConfirm(next)
      return
    }
    onConfirm(true)
  }

  return (
    <div className={styles.backdrop} onClick={onCancel} role="presentation">
      <div
        className={styles.dialog}
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id={titleId} className={styles.title}>{title}</h2>
        {message && <p className={styles.message}>{message}</p>}

        {input && (
          <div className={styles.field}>
            {input.label && <label htmlFor={inputId}>{input.label}</label>}
            <input
              ref={initialFocusRef}
              id={inputId}
              className={styles.input}
              type={input.type || 'text'}
              value={value}
              autoComplete="new-password"
              onChange={(event) => {
                setValue(event.target.value)
                if (fieldError) setFieldError('')
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault()
                  submit()
                }
              }}
            />
            {fieldError && <p className={styles.fieldError}>{fieldError}</p>}
          </div>
        )}

        <div className={styles.actions}>
          <button
            ref={input ? undefined : initialFocusRef}
            type="button"
            className={styles.cancel}
            onClick={onCancel}
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            className={danger ? styles.confirmDanger : styles.confirm}
            onClick={submit}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
