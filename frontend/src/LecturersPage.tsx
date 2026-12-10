import { useEffect, useMemo, useState } from 'react'
import { api, errorText, numOrNull, orNull, ROLES } from './api'
import { ConfirmDialog, Field, FormError, Modal, RowActions, useToast } from './crud-ui'
import { useApiList } from './useApiList'
import './catalog.css'

type Lecturer = {
  lecturer_id: string
  staff_id: string | null
  lecture_name: string | null
  email: string | null
  position: string | null
  degree: string | null
  seniority: number | null
}
type Relation = { lecturer_id: string; course_id: string; teaching_count: number | null; role: string | null; course_name: string | null }
type CourseOption = { course_id: string; course_name: string | null }

const PAGE_SIZE = 10
const show = (value: string | number | null | undefined) => (value === null || value === undefined || String(value).trim() === '' ? '—' : String(value))

function LecturerForm({ lecturer, onClose, onSaved }: { lecturer: Lecturer | null; onClose: () => void; onSaved: (message: string) => void }) {
  const editing = lecturer !== null
  const [form, setForm] = useState({
    lecturer_id: lecturer?.lecturer_id ?? '',
    lecture_name: lecturer?.lecture_name ?? '',
    staff_id: lecturer?.staff_id ?? '',
    email: lecturer?.email ?? '',
    position: lecturer?.position ?? '',
    degree: lecturer?.degree ?? '',
    seniority: lecturer?.seniority === null || lecturer?.seniority === undefined ? '' : String(lecturer.seniority),
  })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (key: keyof typeof form) => (event: { target: { value: string } }) => setForm({ ...form, [key]: event.target.value })

  async function save() {
    if (!form.lecturer_id.trim()) return setError('Nhập mã giảng viên')
    if (!form.lecture_name.trim()) return setError('Nhập họ tên giảng viên')
    if (form.email.trim() && !/^\S+@\S+\.\S+$/.test(form.email.trim())) return setError('Email không đúng định dạng')
    if (form.seniority.trim() && (Number.isNaN(Number(form.seniority)) || Number(form.seniority) < 0)) return setError('Thâm niên phải là số không âm')
    const body = {
      lecture_name: form.lecture_name.trim(), staff_id: orNull(form.staff_id), email: orNull(form.email),
      position: orNull(form.position), degree: orNull(form.degree), seniority: numOrNull(form.seniority),
    }
    setBusy(true)
    setError('')
    try {
      if (editing) await api(`/api/lecturers/${encodeURIComponent(lecturer.lecturer_id)}`, { method: 'PUT', json: body })
      else await api('/api/lecturers/', { method: 'POST', json: { lecturer_id: form.lecturer_id.trim(), ...body } })
      onSaved(editing ? `Đã cập nhật ${form.lecture_name}` : `Đã thêm giảng viên ${form.lecture_name}`)
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return <Modal title={editing ? 'Sửa thông tin giảng viên' : 'Thêm giảng viên'} eyebrow="GIẢNG VIÊN" onClose={onClose} onSubmit={() => void save()} footer={<>
    <button type="button" className="crud-btn" onClick={onClose}>Huỷ</button>
    <button type="submit" className="crud-btn primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu'}</button>
  </>}>
    <Field label="Mã giảng viên" required hint={editing ? 'Khoá chính, không đổi được' : undefined}><input value={form.lecturer_id} onChange={set('lecturer_id')} disabled={editing} autoFocus={!editing} /></Field>
    <Field label="Mã cán bộ"><input value={form.staff_id} onChange={set('staff_id')} /></Field>
    <Field label="Họ và tên" required span={2}><input value={form.lecture_name} onChange={set('lecture_name')} autoFocus={editing} /></Field>
    <Field label="Email" span={2}><input type="email" value={form.email} onChange={set('email')} placeholder="ten@hust.edu.vn" /></Field>
    <Field label="Chức danh"><input value={form.position} onChange={set('position')} placeholder="VD: Giảng viên chính" /></Field>
    <Field label="Học vị"><input value={form.degree} onChange={set('degree')} placeholder="VD: TS, ThS" /></Field>
    <Field label="Thâm niên (năm)"><input type="number" min={0} step="0.5" value={form.seniority} onChange={set('seniority')} /></Field>
    {error && <FormError message={error} />}
  </Modal>
}

/** Quan hệ giảng viên – môn (bảng lecturer_courses): quyết định GA được xếp giảng viên vào lớp nào. */
function Competencies({ lecturerId, onChanged }: { lecturerId: string; onChanged: (message: string) => void }) {
  const [items, setItems] = useState<Relation[]>([])
  const [courses, setCourses] = useState<CourseOption[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [newCourse, setNewCourse] = useState('')
  const [newRole, setNewRole] = useState('MEMBER')
  const [removing, setRemoving] = useState<Relation | null>(null)

  async function load() {
    setLoading(true)
    try {
      setItems(await api<Relation[]>(`/api/lecturer-courses/?lecturer_id=${encodeURIComponent(lecturerId)}`))
      setError('')
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    api<CourseOption[]>('/api/courses/?limit=5000').then(setCourses).catch(() => undefined)
  }, [lecturerId])

  async function add() {
    const courseId = newCourse.trim().split(' ')[0]
    if (!courseId) return setError('Chọn môn học')
    try {
      await api('/api/lecturer-courses/', { method: 'POST', json: { lecturer_id: lecturerId, course_id: courseId, role: newRole, teaching_count: 0 } })
      setNewCourse('')
      await load()
      onChanged(`Đã gán môn ${courseId}`)
    } catch (cause) {
      setError(errorText(cause))
    }
  }

  async function changeRole(relation: Relation, role: string) {
    try {
      await api(`/api/lecturer-courses/${encodeURIComponent(lecturerId)}/${encodeURIComponent(relation.course_id)}`, { method: 'PUT', json: { role } })
      await load()
      onChanged(`Đã đổi vai trò môn ${relation.course_id}`)
    } catch (cause) {
      setError(errorText(cause))
    }
  }

  const assigned = new Set(items.map((i) => i.course_id))

  return <div className="crud-competency">
    <div className="crud-competency-head"><h3>Môn có thể dạy ({items.length})</h3></div>
    {loading ? <p className="crud-muted">Đang tải…</p> : items.length === 0 ? <p className="crud-muted">Chưa gán môn nào. GA sẽ không xếp giảng viên này vào lớp nào.</p> : <ul>
      {items.map((r) => <li key={r.course_id}>
        <div><strong>{r.course_id}</strong><small>{r.course_name ?? '—'} · đã dạy {r.teaching_count ?? 0} lần</small></div>
        <select value={(r.role ?? 'MEMBER').toUpperCase()} onChange={(e) => void changeRole(r, e.target.value)} aria-label={`Vai trò môn ${r.course_id}`}>{ROLES.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select>
        <RowActions onDelete={() => setRemoving(r)} />
      </li>)}
    </ul>}
    <div className="crud-competency-add">
      <input list={`courses-${lecturerId}`} value={newCourse} onChange={(e) => setNewCourse(e.target.value)} placeholder="Gõ mã hoặc tên môn…" aria-label="Môn cần gán" />
      <datalist id={`courses-${lecturerId}`}>{courses.filter((c) => !assigned.has(c.course_id)).map((c) => <option key={c.course_id} value={`${c.course_id} ${c.course_name ?? ''}`.trim()} />)}</datalist>
      <select value={newRole} onChange={(e) => setNewRole(e.target.value)} aria-label="Vai trò">{ROLES.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select>
      <button type="button" className="crud-btn small primary" onClick={() => void add()}>Gán môn</button>
    </div>
    {error && <div className="crud-error" role="alert">{error}</div>}
    {removing && <ConfirmDialog title={`Gỡ môn ${removing.course_id}?`} message="Giảng viên sẽ không còn được GA xếp vào các lớp của môn này. Các phân công đã lưu không bị ảnh hưởng." confirmLabel="Gỡ môn" onClose={() => setRemoving(null)} onConfirm={async () => {
      await api(`/api/lecturer-courses/${encodeURIComponent(lecturerId)}/${encodeURIComponent(removing.course_id)}`, { method: 'DELETE' })
      await load()
      onChanged(`Đã gỡ môn ${removing.course_id}`)
    }} />}
  </div>
}

export default function LecturersPage() {
  const { items, state, error, reload } = useApiList<Lecturer>('/api/lecturers/?limit=5000')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<Lecturer | null>(null)
  const [editing, setEditing] = useState<Lecturer | null | undefined>(undefined)
  const [deleting, setDeleting] = useState<Lecturer | null>(null)
  const [toast, showToast] = useToast()

  const filtered = useMemo(() => {
    const keyword = query.trim().toLocaleLowerCase('vi')
    if (!keyword) return items
    return items.filter((item) => [item.lecturer_id, item.lecture_name, item.staff_id, item.email]
      .some((value) => value?.toLocaleLowerCase('vi').includes(keyword)))
  }, [items, query])
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const visible = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  function saved(message: string) {
    setEditing(undefined)
    setSelected(null)
    showToast(message)
    reload()
  }

  return <div className="catalog-page">
    <div className="catalog-summary"><div><span>Tổng giảng viên</span><strong>{items.length.toLocaleString('vi-VN')}</strong><small>Dữ liệu từ backend</small></div><div><span>Kết quả tìm kiếm</span><strong>{filtered.length.toLocaleString('vi-VN')}</strong><small>Trong danh sách hiện tại</small></div></div>
    <section className="catalog-section" aria-labelledby="lecturers-title">
      <div className="catalog-section-head"><div><h2 id="lecturers-title">Danh sách giảng viên</h2><p>Quản lý hồ sơ giảng viên và các môn có thể dạy</p></div><div className="crud-head-actions"><button type="button" onClick={reload} disabled={state === 'loading'}>Tải lại</button><button type="button" className="crud-btn primary" onClick={() => setEditing(null)}>+ Thêm giảng viên</button></div></div>
      <div className="catalog-toolbar"><label><span className="catalog-sr-only">Tìm giảng viên</span><input value={query} onChange={(event) => { setQuery(event.target.value); setPage(1) }} placeholder="Tìm tên, mã giảng viên, email..." /></label><span>{filtered.length.toLocaleString('vi-VN')} giảng viên</span></div>
      {state === 'error' && <div className="catalog-alert" role="alert"><strong>Không tải được API giảng viên</strong><span>{error}. Kiểm tra FastAPI ở cổng 8000 rồi thử lại.</span></div>}
      <div className="catalog-table-wrap"><table className="catalog-table"><thead><tr><th scope="col">Giảng viên</th><th scope="col">Mã GV</th><th scope="col">Mã cán bộ</th><th scope="col">Email</th><th scope="col">Chức danh</th><th scope="col">Học vị</th><th scope="col"><span className="catalog-sr-only">Thao tác</span></th></tr></thead><tbody>{visible.map((lecturer) => <tr key={lecturer.lecturer_id}><td className="catalog-name">{show(lecturer.lecture_name)}</td><td className="catalog-code">{lecturer.lecturer_id}</td><td>{show(lecturer.staff_id)}</td><td>{show(lecturer.email)}</td><td>{show(lecturer.position)}</td><td>{show(lecturer.degree)}</td><td><div className="crud-row-actions"><button className="catalog-detail-button" type="button" onClick={() => setSelected(lecturer)}>Hồ sơ</button><RowActions onEdit={() => setEditing(lecturer)} onDelete={() => setDeleting(lecturer)} /></div></td></tr>)}</tbody></table>{visible.length === 0 && <div className="catalog-empty"><strong>{state === 'loading' ? 'Đang tải giảng viên…' : state === 'error' ? 'Chưa có dữ liệu để hiển thị' : items.length === 0 ? 'API hoạt động nhưng chưa có giảng viên' : 'Không tìm thấy giảng viên phù hợp'}</strong><span>{state === 'ready' && items.length === 0 ? 'Bấm "Thêm giảng viên" hoặc nạp dữ liệu seed.' : state === 'ready' ? 'Thử từ khóa tìm kiếm khác.' : 'Danh sách sẽ xuất hiện khi API trả dữ liệu.'}</span></div>}</div>
      <div className="catalog-footer"><span>{filtered.length ? `Hiển thị ${(page - 1) * PAGE_SIZE + 1}–${Math.min(page * PAGE_SIZE, filtered.length)} / ${filtered.length.toLocaleString('vi-VN')}` : '0 kết quả'}</span><div><button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} aria-label="Trang trước">‹</button><span>Trang {page} / {totalPages}</span><button type="button" disabled={page === totalPages} onClick={() => setPage(page + 1)} aria-label="Trang sau">›</button></div></div>
    </section>
    {selected && <div className="catalog-backdrop" onClick={() => setSelected(null)}><section className="catalog-drawer" role="dialog" aria-modal="true" aria-labelledby="lecturer-detail-title" onClick={(event) => event.stopPropagation()}>
      <div className="catalog-drawer-head"><div><span>HỒ SƠ GIẢNG VIÊN</span><h2 id="lecturer-detail-title">{show(selected.lecture_name)}</h2><p>{selected.lecturer_id}</p></div><button type="button" onClick={() => setSelected(null)} aria-label="Đóng chi tiết">×</button></div>
      <dl><div><dt>Mã giảng viên</dt><dd>{selected.lecturer_id}</dd></div><div><dt>Mã cán bộ</dt><dd>{show(selected.staff_id)}</dd></div><div><dt>Email</dt><dd>{show(selected.email)}</dd></div><div><dt>Chức danh</dt><dd>{show(selected.position)}</dd></div><div><dt>Học vị</dt><dd>{show(selected.degree)}</dd></div><div><dt>Thâm niên</dt><dd>{show(selected.seniority)}</dd></div></dl>
      <div className="crud-competency"><div className="crud-head-actions"><button type="button" className="crud-btn" onClick={() => setEditing(selected)}>Sửa hồ sơ</button><button type="button" className="crud-btn" onClick={() => setDeleting(selected)}>Xoá</button></div></div>
      <Competencies lecturerId={selected.lecturer_id} onChanged={showToast} />
    </section></div>}
    {editing !== undefined && <LecturerForm lecturer={editing} onClose={() => setEditing(undefined)} onSaved={saved} />}
    {deleting && <ConfirmDialog title="Xoá giảng viên?" message={<>Giảng viên <b>{deleting.lecture_name}</b> ({deleting.lecturer_id}) sẽ bị xoá. Nếu còn môn được gán hoặc lớp đã phân công, hệ thống sẽ chặn và báo lý do.</>} onClose={() => setDeleting(null)} onConfirm={async () => {
      await api(`/api/lecturers/${encodeURIComponent(deleting.lecturer_id)}`, { method: 'DELETE' })
      saved(`Đã xoá giảng viên ${deleting.lecturer_id}`)
    }} />}
    {toast}
  </div>
}
