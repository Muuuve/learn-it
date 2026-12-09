import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react'
import ConfirmDialog from '../components/ConfirmDialog'

const ConfirmContext = createContext(null)

export function ConfirmProvider({ children }) {
  const [dialog, setDialog] = useState(null)
  const resolveRef = useRef(null)

  const close = useCallback((result) => {
    const resolve = resolveRef.current
    resolveRef.current = null
    setDialog(null)
    resolve?.(result)
  }, [])

  const confirm = useCallback((messageOrOptions, maybeOptions = {}) => {
    const options = typeof messageOrOptions === 'string'
      ? { message: messageOrOptions, ...maybeOptions }
      : { ...messageOrOptions }

    return new Promise((resolve) => {
      resolveRef.current = resolve
      setDialog({
        mode: 'confirm',
        title: options.title || 'Подтверждение',
        message: options.message || '',
        confirmLabel: options.confirmLabel || 'Подтвердить',
        cancelLabel: options.cancelLabel || 'Отмена',
        danger: Boolean(options.danger),
        input: null,
      })
    })
  }, [])

  const prompt = useCallback((options = {}) => new Promise((resolve) => {
    resolveRef.current = resolve
    setDialog({
      mode: 'prompt',
      title: options.title || 'Ввод',
      message: options.message || '',
      confirmLabel: options.confirmLabel || 'Сохранить',
      cancelLabel: options.cancelLabel || 'Отмена',
      danger: Boolean(options.danger),
      input: {
        label: options.label || '',
        type: options.inputType || 'text',
        minLength: options.minLength ?? 0,
        errorMessage: options.errorMessage || '',
      },
    })
  }), [])

  const value = useMemo(() => ({ confirm, prompt }), [confirm, prompt])

  return (
    <ConfirmContext.Provider value={value}>
      {children}
      {dialog && (
        <ConfirmDialog
          title={dialog.title}
          message={dialog.message}
          confirmLabel={dialog.confirmLabel}
          cancelLabel={dialog.cancelLabel}
          danger={dialog.danger}
          input={dialog.input}
          onConfirm={(result) => close(dialog.mode === 'prompt' ? result : true)}
          onCancel={() => close(dialog.mode === 'prompt' ? null : false)}
        />
      )}
    </ConfirmContext.Provider>
  )
}

export function useConfirm() {
  const ctx = useContext(ConfirmContext)
  if (!ctx) {
    throw new Error('useConfirm must be used within ConfirmProvider')
  }
  return ctx.confirm
}

export function usePrompt() {
  const ctx = useContext(ConfirmContext)
  if (!ctx) {
    throw new Error('usePrompt must be used within ConfirmProvider')
  }
  return ctx.prompt
}
