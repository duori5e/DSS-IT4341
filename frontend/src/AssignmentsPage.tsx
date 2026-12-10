import { useEffect, useMemo, useState } from 'react'
import { api, errorText, roleLabel } from './api'
import { ConfirmDialog, Field, FormError, Modal, RowActions, useToast } from './crud-ui'
import './catalog.css'
import './scenario.css'

type Assignment = {
  class_id: string
  lecturer_id: string
  term: string | null
  course_id: string | null
  course_name: string | null
  lecturer_name: string | null
  day: string | null
  time: string | null
  room: string | null
}
type ClassLite = { class_id: string; course_id: string | null; term: string | null }
type Candidate = { lecturer_id: string; lecturer_name: string | null; role: string | null; teaching_count: number | null }

const PAGE_SIZE = 12
const dayText = (day: string | null) => (!day ? '—' : day === '8' ? 'CN' : `Thứ ${day}`)
const timeText = (time: string | null) => {
  const m = time?.match(/^(\d{2})(\d{2})-(\d{2})(\d{2})$/)
  return m ? `${m[1]}:${m[2]}–${m[3]}:${m[4]}` : time || ''
}

/** Gán / đổi giảng viên cho một lớp. Backend kiểm tra năng lực (lecturer_courses) và trùng lịch. */
function AssignForm({ term, classes, current, initialClassId, onClose, onSaved }: {
  term: string
  initialClassId?: string
  classes: ClassLite[]
  current: Assignment | null
  onClose: () => void
  onSaved: (message: string) => void
}) {
  const [classId, setClassId] = useState(current?.class_id ?? initialClassId ?? '')
  const [lecturerId, setLecturerId] = useState(current?.lecturer_id ?? '')
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const target = classes.find((c) => c.class_id === classId.trim())

  useEffect(() => {
    setCandidates([])
    if (!target?.course_id) return
    api<Candidate[]>(`/api/lecturer-courses/?course_id=${encodeURIComponent(target.course_id)}`)
      .then((list) => setCandidates(list.filter((c) => (c.role ?? '').toUpperCase() !== 'INELIGIBLE')))
      .catch((cause) => setError(errorText(cause)))
  }, [target?.course_id])

  async function save() {
    if (!target) return setError(`Không tìm thấy lớp "${classId}" trong học kỳ ${term}`)
    if (!lecturerId) return setError('Chọn giảng viên')
    setBusy(true)
    setError('')
    try {
      await api(`/api/assignments/${encodeURIComponent(target.class_id)}`, { method: 'PUT', json: { lecturer_id: lecturerId } })
      onSaved(`Đã phân công lớp ${target.class_id} cho ${lecturerId}`)
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return <Modal title={current ? `Đổi giảng viên lớp ${current.class_id}` : 'Thêm phân công'} eyebrow="PHÂN CÔNG" onClose={onClose} onSubmit={() => void save()} footer={<>
    <button type="button" className="crud-btn" onClick={onClose}>Huỷ</button>
    <button type="submit" className="crud-btn primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu phân công'}</button>
  </>}>
    <Field label="Lớp học phần" required span={2} hint={target ? `Môn ${target.course_id} · học kỳ ${target.term}` : `Các lớp thuộc học kỳ ${term}`}>
      <input list="assign-classes" value={classId} onChange={(e) => { setClassId(e.target.value); setLecturerId('') }} disabled={current !== null} autoFocus={!current} placeholder="Gõ mã lớp…" />
      <datalist id="assign-classes">{classes.map((c) => <option key={c.class_id} value={c.class_id}>{c.course_id}</option>)}</datalist>
    </Field>
    <Field label="Giảng viên" required span={2} hint={target && candidates.length === 0 ? 'Môn này chưa có giảng viên nào được gán. Vào trang Giảng viên → Hồ sơ → Gán môn.' : 'Chỉ liệt kê giảng viên được gán dạy môn này'}>
      <select value={lecturerId} onChange={(e) => setLecturerId(e.target.value)} disabled={!target || candidates.length === 0}>
        <option value="">— Chọn giảng viên —</option>
        {candidates.map((c) => <option key={c.lecturer_id} value={c.lecturer_id}>{c.lecturer_name ?? c.lecturer_id} ({c.lecturer_id}) · {roleLabel(c.role)} · đã dạy {c.teaching_count ?? 0}</option>)}
      </select>
    </Field>
    <p className="crud-hint">Hệ thống sẽ từ chối nếu giảng viên bị trùng lịch với một lớp khác đã phân công trong cùng học kỳ.</p>
    {error && <FormError message={error} />}
  </Modal>
}

export default function AssignmentsPage() {
  const [termInput, setTermInput] = useState('20261')
  const [term, setTerm] = useState('20261')
  const [rows, setRows] = useState<Assignment[]>([])
  const [classes, setClasses] = useState<ClassLite[]>([])
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [onlyMissing, setOnlyMissing] = useState(false)
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState<Assignment | null | undefined>(undefined)
  const [deleting, setDeleting] = useState<Assignment | null>(null)
  const [clearing, setClearing] = useState(false)
  const [toast, showToast] = useToast()

  async function load() {
    setState('loading')
    try {
      const [list, classList] = await Promise.all([
        api<Assignment[]>(`/api/assignments/?term=${encodeURIComponent(term)}`),
        api<ClassLite[]>(`/api/classes/?term=${encodeURIComponent(term)}&limit=5000`),
      ])
      setRows(list)
      setClasses(classList)
      setState('ready')
    } catch (cause) {
      setError(errorText(cause))
      setState('error')
    }
  }

  useEffect(() => { void load(); setPage(1) }, [term])

  const assignedIds = useMemo(() => new Set(rows.map((r) => r.class_id)), [rows])
  const missing = useMemo(() => classes.filter((c) => !assignedIds.has(c.class_id)), [classes, assignedIds])
  const lecturerCount = useMemo(() => new Set(rows.map((r) => r.lecturer_id)).size, [rows])

  const filtered = useMemo(() => {
    const keyword = query.trim().toLocaleLowerCase('vi')
    if (onlyMissing) {
      return missing
        .filter((c) => !keyword || [c.class_id, c.course_id].some((v) => (v ?? '').toLocaleLowerCase('vi').includes(keyword)))
        .map((c): Assignment => ({ class_id: c.class_id, course_id: c.course_id, term: c.term, lecturer_id: '', lecturer_name: null, course_name: null, day: null, time: null, room: null }))
    }
    if (!keyword) return rows
    return rows.filter((r) => [r.class_id, r.course_id, r.course_name, r.lecturer_id, r.lecturer_name].some((v) => (v ?? '').toLocaleLowerCase('vi').includes(keyword)))
  }, [rows, missing, query, onlyMissing])
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const visible = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  function saved(message: string) {
    setEditing(undefined)
    showToast(message)
    void load()
  }

  return <div className="catalog-page">
    <div className="scenario-summary">
      <div><span>Lớp trong học kỳ</span><strong>{classes.length.toLocaleString('vi-VN')}</strong><small>Học kỳ {term}</small></div>
      <div><span>Đã phân công</span><strong>{assignedIds.size.toLocaleString('vi-VN')}</strong><small>{classes.length ? Math.round((assignedIds.size / classes.length) * 100) : 0}% số lớp</small></div>
      <div className={missing.length ? 'warn' : ''}><span>Chưa có giảng viên</span><strong>{missing.length.toLocaleString('vi-VN')}</strong><small>Chạy GA hoặc gán tay</small></div>
      <div><span>Giảng viên tham gia</span><strong>{lecturerCount.toLocaleString('vi-VN')}</strong><small>Có ít nhất một lớp</small></div>
    </div>

    <section className="catalog-section" aria-labelledby="assign-title">
      <div className="catalog-section-head"><div><h2 id="assign-title">Phân công chính thức</h2><p>Dữ liệu trong bảng class_lectures. Lưu từ phương án GA ở trang Kịch bản DSS, hoặc gán và sửa tay ở đây.</p></div>
        <div className="crud-head-actions">
          <form className="scenario-inline" onSubmit={(e) => { e.preventDefault(); if (termInput.trim()) setTerm(termInput.trim()) }}><input className="crud-input" style={{ width: 110 }} value={termInput} onChange={(e) => setTermInput(e.target.value)} aria-label="Học kỳ" /><button type="submit" className="crud-btn">Xem</button></form>
          {rows.length > 0 && <button type="button" className="crud-btn" onClick={() => setClearing(true)}>Xoá toàn bộ kỳ</button>}
          <button type="button" className="crud-btn primary" onClick={() => setEditing(null)} disabled={state !== 'ready' || classes.length === 0}>+ Thêm phân công</button>
        </div>
      </div>
      <div className="catalog-toolbar">
        <label><span className="catalog-sr-only">Tìm phân công</span><input value={query} onChange={(e) => { setQuery(e.target.value); setPage(1) }} placeholder="Tìm lớp, môn, giảng viên..." /></label>
        <label className="scenario-check"><input type="checkbox" checked={onlyMissing} onChange={(e) => { setOnlyMissing(e.target.checked); setPage(1) }} /> Chỉ lớp chưa có giảng viên</label>
      </div>
      {state === 'error' && <div className="catalog-alert" role="alert"><strong>Không tải được phân công</strong><span>{error}</span></div>}
      <div className="catalog-table-wrap"><table className="catalog-table"><thead><tr><th scope="col">Mã lớp</th><th scope="col">Môn học</th><th scope="col">Lịch</th><th scope="col">Giảng viên</th><th scope="col"><span className="catalog-sr-only">Thao tác</span></th></tr></thead><tbody>
        {visible.map((r) => <tr key={`${r.class_id}-${r.lecturer_id}`}>
          <td className="catalog-code">{r.class_id}</td>
          <td><span className="catalog-name">{r.course_id ?? '—'}</span>{r.course_name && <div className="scenario-sub">{r.course_name}</div>}</td>
          <td>{r.day ? `${dayText(r.day)} ${timeText(r.time)}` : '—'}{r.room && <div className="scenario-sub">{r.room}</div>}</td>
          <td>{r.lecturer_id ? <><span className="catalog-name">{r.lecturer_name ?? r.lecturer_id}</span><div className="scenario-sub">{r.lecturer_id}</div></> : <span className="scenario-badge danger">Chưa phân công</span>}</td>
          <td>{r.lecturer_id ? <RowActions onEdit={() => setEditing(r)} onDelete={() => setDeleting(r)} /> : <button type="button" className="crud-btn small" onClick={() => setEditing({ ...r })}>Gán GV</button>}</td>
        </tr>)}
      </tbody></table>
        {state === 'loading' && <div className="catalog-empty"><strong>Đang tải…</strong></div>}
        {state === 'ready' && filtered.length === 0 && <div className="catalog-empty"><strong>{onlyMissing ? 'Mọi lớp đều đã có giảng viên' : rows.length ? 'Không có kết quả' : `Học kỳ ${term} chưa có phân công`}</strong><span>{rows.length ? 'Thử từ khóa khác.' : 'Chạy GA ở trang Kịch bản DSS rồi bấm "Lưu vào CSDL", hoặc thêm tay.'}</span></div>}
      </div>
      <div className="catalog-footer"><span>{filtered.length.toLocaleString('vi-VN')} dòng</span><div><button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} aria-label="Trang trước">‹</button><span>Trang {page} / {totalPages}</span><button type="button" disabled={page === totalPages} onClick={() => setPage(page + 1)} aria-label="Trang sau">›</button></div></div>
    </section>

    {editing !== undefined && <AssignForm term={term} classes={classes} current={editing && editing.lecturer_id ? editing : null} initialClassId={editing?.class_id} key={editing?.class_id ?? 'new'} onClose={() => setEditing(undefined)} onSaved={saved} />}
    {deleting && <ConfirmDialog title={`Bỏ phân công lớp ${deleting.class_id}?`} message={<>Lớp <b>{deleting.class_id}</b> sẽ không còn giảng viên <b>{deleting.lecturer_name ?? deleting.lecturer_id}</b>.</>} confirmLabel="Bỏ phân công" onClose={() => setDeleting(null)} onConfirm={async () => {
      await api(`/api/assignments/${encodeURIComponent(deleting.class_id)}/${encodeURIComponent(deleting.lecturer_id)}`, { method: 'DELETE' })
      saved(`Đã bỏ phân công lớp ${deleting.class_id}`)
    }} />}
    {clearing && <ConfirmDialog title={`Xoá toàn bộ phân công kỳ ${term}?`} message={`${rows.length} dòng phân công của học kỳ ${term} sẽ bị xoá. Dữ liệu lớp và giảng viên không bị ảnh hưởng.`} confirmLabel="Xoá toàn bộ" onClose={() => setClearing(false)} onConfirm={async () => {
      await api(`/api/assignments/?term=${encodeURIComponent(term)}`, { method: 'DELETE' })
      saved(`Đã xoá ${rows.length} phân công kỳ ${term}`)
    }} />}
    {toast}
  </div>
}
