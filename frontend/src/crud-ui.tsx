import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { errorText } from './api'
import './crud.css'

export function Modal({ title, eyebrow, onClose, children, footer, wide, onSubmit }: {
  title: string
  eyebrow?: string
  onClose: () => void
  children: ReactNode
  footer: ReactNode
  wide?: boolean
  onSubmit?: () => void
}) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const submit = (event: FormEvent) => { event.preventDefault(); onSubmit?.() }

  return <div className="crud-backdrop" onMouseDown={onClose}>
    <form className={`crud-modal ${wide ? 'wide' : ''}`} role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()} onSubmit={submit} noValidate>
      <div className="crud-modal-head"><div>{eyebrow && <span>{eyebrow}</span>}<h2>{title}</h2></div><button type="button" onClick={onClose} aria-label="Đóng">×</button></div>
      <div className="crud-modal-body">{children}</div>
      <div className="crud-modal-foot">{footer}</div>
    </form>
  </div>
}

/** Hộp xác nhận cho thao tác xoá: tự xử lý trạng thái đang chạy và hiện lỗi từ API (VD: 409 còn dữ liệu phụ thuộc). */
export function ConfirmDialog({ title, message, confirmLabel = 'Xoá', onConfirm, onClose }: {
  title: string
  message: ReactNode
  confirmLabel?: string
  onConfirm: () => Promise<void>
  onClose: () => void
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function run() {
    setBusy(true)
    setError('')
    try {
      await onConfirm()
      onClose()
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }
  return <Modal title={title} eyebrow="XÁC NHẬN" onClose={onClose} onSubmit={() => void run()} footer={<>
    <button type="button" className="crud-btn" onClick={onClose}>Huỷ</button>
    <button type="submit" className="crud-btn danger" disabled={busy}>{busy ? 'Đang xử lý…' : confirmLabel}</button>
  </>}>
    <p className="crud-confirm-text">{message}</p>
    {error && <FormError message={error} />}
  </Modal>
}

export function FormError({ message }: { message: string }) {
  return <div className="crud-error" role="alert">{message}</div>
}

export function Field({ label, hint, required, children, span }: { label: string; hint?: string; required?: boolean; children: ReactNode; span?: 1 | 2 }) {
  return <label className={`crud-field ${span === 2 ? 'span-2' : ''}`}>
    <span>{label}{required && <b aria-hidden="true"> *</b>}</span>
    {children}
    {hint && <small>{hint}</small>}
  </label>
}

export function useToast() {
  const [message, setMessage] = useState('')
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const show = (text: string) => {
    setMessage(text)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setMessage(''), 3200)
  }
  const node = message ? <div className="crud-toast" role="status">{message}</div> : null
  return [node, show] as const
}

/** Cặp nút Sửa / Xoá trong một dòng bảng. */
export function RowActions({ onEdit, onDelete, disabled }: { onEdit?: () => void; onDelete?: () => void; disabled?: boolean }) {
  return <div className="crud-row-actions">
    {onEdit && <button type="button" className="crud-icon-btn" onClick={onEdit} disabled={disabled} aria-label="Sửa" title="Sửa"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 20h4L19 9l-4-4L4 16v4Z" /><path d="m13.5 6.5 4 4" /></svg></button>}
    {onDelete && <button type="button" className="crud-icon-btn danger" onClick={onDelete} disabled={disabled} aria-label="Xoá" title="Xoá"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" /></svg></button>}
  </div>
}
