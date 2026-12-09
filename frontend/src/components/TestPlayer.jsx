import { useMemo, useState } from 'react'
import styles from './TestPlayer.module.css'

function parseQuestions(content) {
  if (!content) return []
  try {
    const data = typeof content === 'string' ? JSON.parse(content) : content
    return Array.isArray(data?.questions) ? data.questions : []
  } catch {
    return []
  }
}

export default function TestPlayer({ material, onSubmit, disabled, completed = false }) {
  const questions = useMemo(() => parseQuestions(material?.content), [material?.content])
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const allAnswered = questions.length > 0 && questions.every((q) => answers[String(q.id)])
  const locked = Boolean(result?.passed) || completed

  async function handleSubmit(event) {
    event.preventDefault()
    if (!allAnswered || busy || disabled || locked) return
    setBusy(true)
    setError('')
    try {
      const payload = await onSubmit(answers)
      setResult(payload)
    } catch (err) {
      setError(err.message || 'Не удалось проверить тест')
    } finally {
      setBusy(false)
    }
  }

  if (!questions.length) {
    return <p className={styles.muted}>Тест пока недоступен</p>
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      {questions.map((question, index) => {
        const qid = String(question.id)
        const detail = result?.details?.[qid]
        return (
          <fieldset key={qid} className={styles.question}>
            <legend>
              {index + 1}. {question.text}
            </legend>
            <div className={styles.options}>
              {(question.options || []).map((option) => {
                const oid = String(option.id)
                const selected = answers[qid] === oid
                return (
                  <label
                    key={oid}
                    className={`${styles.option} ${selected ? styles.optionSelected : ''} ${
                      detail === true && selected ? styles.optionCorrect : ''
                    } ${detail === false && selected ? styles.optionWrong : ''}`}
                  >
                    <input
                      type="radio"
                      name={`q-${material.id}-${qid}`}
                      value={oid}
                      checked={selected}
                      disabled={locked || disabled}
                      onChange={() => {
                        setResult(null)
                        setAnswers((prev) => ({ ...prev, [qid]: oid }))
                      }}
                    />
                    <span>{option.text}</span>
                  </label>
                )
              })}
            </div>
            {detail === true && <p className={styles.ok}>Верно</p>}
            {detail === false && <p className={styles.bad}>Неверно</p>}
          </fieldset>
        )
      })}

      {result && (
        <p className={result.passed ? styles.ok : styles.bad}>
          {result.passed
            ? `Тест сдан: ${result.score} из ${result.total}`
            : `Результат: ${result.score} из ${result.total}. Исправьте ответы и попробуйте снова`}
        </p>
      )}

      {!result && completed && (
        <p className={styles.ok}>Тест уже пройден</p>
      )}

      {error && <p className={styles.bad}>{error}</p>}

      {!locked && (
        <button type="submit" disabled={!allAnswered || busy || disabled}>
          {busy ? 'Проверка…' : 'Проверить ответы'}
        </button>
      )}
    </form>
  )
}
