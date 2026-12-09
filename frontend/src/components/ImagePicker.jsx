import { useEffect, useState } from 'react'
import { mediaUrl } from '../api/client'
import styles from './ImagePicker.module.css'

export default function ImagePicker({
  label,
  fileKey,
  file,
  existingPath,
  onFileChange,
  onRemove,
  round = false,
}) {
  const [previewUrl, setPreviewUrl] = useState(null)

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null)
      return undefined
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const preview = previewUrl || (existingPath ? mediaUrl(existingPath) : null)

  return (
    <div className={styles.wrap}>
      <label>
        {label}
        <input
          key={fileKey}
          type="file"
          accept="image/*"
          onChange={(e) => onFileChange(e.target.files?.[0] || null)}
        />
      </label>

      {preview && (
        <div className={styles.previewRow}>
          <img
            src={preview}
            alt=""
            className={round ? styles.previewRound : styles.preview}
          />
          <div className={styles.meta}>
            {file ? <p className={styles.name}>{file.name}</p> : <p className={styles.name}>Текущее изображение</p>}
            {onRemove && (
              <button type="button" className={styles.remove} onClick={onRemove}>
                Удалить изображение
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
