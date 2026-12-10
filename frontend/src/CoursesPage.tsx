import { useMemo, useState } from 'react'
import { api, errorText, numOrNull } from './api'
import { ConfirmDialog, Field, FormError, Modal, RowActions, useToast } from './crud-ui'
import { useApiList } from './useApiList'
import './catalog.css'

type Course = {
  course_id: string
  course_name: string | null
  weight: number | null
  lt_bt: number | null
  bt: number | null
  tn: number | null
}

const PAGE_SIZE = 10
const show = (value: string | number | null | undefined) => value === null || value === undefined || value === '' ? '—' : String(value)
const str = (value: number | string | null | undefined) => (value === null || value === undefined ? '' : String(value))

function CourseForm({ course, onClose, onSaved }: { course: Course | null; onClose: () => void; onSaved: (message: string) => void }) {
  const editing = course !== null
  const [form, setForm] = useState({
    course_id: course?.course_id ?? '',
    course_name: course?.course_name ?? '',
    weight: str(course?.weight),
    lt_bt: str(course?.lt_bt),
    bt: str(course?.bt),
    tn: str(course?.tn),
  })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (key: keyof typeof form) => (event: { target: { value: string } }) => setForm({ ...form, [key]: event.target.value })

  async function save() {
    if (!form.course_id.trim()) return setError('Nhập mã môn học')
    if (!form.course_name.trim()) return setError('Nhập tên môn học')
    const numbers = [form.weight, form.lt_bt, form.bt, form.tn]
    if (numbers.some((v) => v.trim() !== '' && (Number.isNaN(Number(v)) || Number(v) < 0))) return setError('Trọng số và số tiết phải là số không âm')
    const body = { course_name: form.course_name.trim(), weight: numOrNull(form.weight), lt_bt: numOrNull(form.lt_bt), bt: numOrNull(form.bt), tn: numOrNull(form.tn) }
    setBusy(true)
    setError('')
    try {
      if (editing) await api(`/api/courses/${encodeURIComponent(course.course_id)}`, { method: 'PUT', json: body })
      else await api('/api/courses/', { method: 'POST', json: { course_id: form.course_id.trim(), ...body } })
      onSaved(editing ? `Đã cập nhật môn ${form.course_id}` : `Đã thêm môn ${form.course_id}`)
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return <Modal title={editing ? `Sửa môn ${course.course_id}` : 'Thêm môn học'} eyebrow="MÔN HỌC" onClose={onClose} onSubmit={() => void save()} footer={<>
    <button type="button" className="crud-btn" onClick={onClose}>Huỷ</button>
    <button type="submit" className="crud-btn primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu'}</button>
  </>}>
    <Field label="Mã môn" required hint={editing ? 'Khoá chính, không đổi được' : 'VD: IT4341'}><input value={form.course_id} onChange={set('course_id')} disabled={editing} autoFocus={!editing} /></Field>
    <Field label="Trọng số" hint="VD: 0.7"><input type="number" step="0.1" min={0} value={form.weight} onChange={set('weight')} /></Field>
    <Field label="Tên môn học" required span={2}><input value={form.course_name} onChange={set('course_name')} autoFocus={editing} /></Field>
    <Field label="Số tiết LT+BT"><input type="number" min={0} value={form.lt_bt} onChange={set('lt_bt')} /></Field>
    <Field label="Số tiết BT"><input type="number" min={0} value={form.bt} onChange={set('bt')} /></Field>
    <Field label="Số tiết TN"><input type="number" min={0} value={form.tn} onChange={set('tn')} /></Field>
    {error && <FormError message={error} />}
  </Modal>
}

export default function CoursesPage() {
  const { items, state, error, reload } = useApiList<Course>('/api/courses/?limit=5000')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<Course | null>(null)
  const [editing, setEditing] = useState<Course | null | undefined>(undefined)
  const [deleting, setDeleting] = useState<Course | null>(null)
  const [toast, showToast] = useToast()

  const filtered = useMemo(() => {
    const keyword = query.trim().toLocaleLowerCase('vi')
    if (!keyword) return items
    return items.filter((item) => [item.course_id, item.course_name]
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
    <div className="catalog-summary"><div><span>Tổng môn học</span><strong>{items.length.toLocaleString('vi-VN')}</strong><small>Dữ liệu từ backend</small></div><div><span>Kết quả tìm kiếm</span><strong>{filtered.length.toLocaleString('vi-VN')}</strong><small>Trong danh sách hiện tại</small></div></div>
    <section className="catalog-section" aria-labelledby="courses-title">
      <div className="catalog-section-head"><div><h2 id="courses-title">Danh sách môn học</h2><p>Thêm, sửa, xoá mã môn, số tiết và trọng số</p></div><div className="crud-head-actions"><button type="button" onClick={reload} disabled={state === 'loading'}>Tải lại</button><button type="button" className="crud-btn primary" onClick={() => setEditing(null)}>+ Thêm môn học</button></div></div>
      <div className="catalog-toolbar"><label><span className="catalog-sr-only">Tìm môn học</span><input value={query} onChange={(event) => { setQuery(event.target.value); setPage(1) }} placeholder="Tìm mã môn hoặc tên môn học..." /></label><span>{filtered.length.toLocaleString('vi-VN')} môn học</span></div>
      {state === 'error' && <div className="catalog-alert" role="alert"><strong>Không tải được API môn học</strong><span>{error}. Kiểm tra FastAPI và cấu trúc bảng courses.</span></div>}
      <div className="catalog-table-wrap"><table className="catalog-table"><thead><tr><th scope="col">Mã môn</th><th scope="col">Tên môn học</th><th scope="col">Trọng số</th><th scope="col">LT+BT</th><th scope="col">BT</th><th scope="col">TN</th><th scope="col"><span className="catalog-sr-only">Thao tác</span></th></tr></thead><tbody>{visible.map((course) => <tr key={course.course_id}><td className="catalog-code">{course.course_id}</td><td className="catalog-name">{show(course.course_name)}</td><td>{show(course.weight)}</td><td>{show(course.lt_bt)}</td><td>{show(course.bt)}</td><td>{show(course.tn)}</td><td><div className="crud-row-actions"><button className="catalog-detail-button" type="button" onClick={() => setSelected(course)}>Chi tiết</button><RowActions onEdit={() => setEditing(course)} onDelete={() => setDeleting(course)} /></div></td></tr>)}</tbody></table>{visible.length === 0 && <div className="catalog-empty"><strong>{state === 'loading' ? 'Đang tải môn học…' : state === 'error' ? 'Chưa có dữ liệu để hiển thị' : items.length === 0 ? 'API hoạt động nhưng chưa có môn học' : 'Không tìm thấy môn học phù hợp'}</strong><span>{state === 'ready' && items.length === 0 ? 'Bấm "Thêm môn học" hoặc nạp dữ liệu seed.' : state === 'ready' ? 'Thử từ khóa tìm kiếm khác.' : 'Danh sách sẽ xuất hiện khi API trả dữ liệu.'}</span></div>}</div>
      <div className="catalog-footer"><span>{filtered.length ? `Hiển thị ${(page - 1) * PAGE_SIZE + 1}–${Math.min(page * PAGE_SIZE, filtered.length)} / ${filtered.length.toLocaleString('vi-VN')}` : '0 kết quả'}</span><div><button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} aria-label="Trang trước">‹</button><span>Trang {page} / {totalPages}</span><button type="button" disabled={page === totalPages} onClick={() => setPage(page + 1)} aria-label="Trang sau">›</button></div></div>
    </section>
    {selected && <div className="catalog-backdrop" onClick={() => setSelected(null)}><section className="catalog-drawer" role="dialog" aria-modal="true" aria-labelledby="course-detail-title" onClick={(event) => event.stopPropagation()}><div className="catalog-drawer-head"><div><span>THÔNG TIN MÔN HỌC</span><h2 id="course-detail-title">{show(selected.course_name)}</h2><p>{selected.course_id}</p></div><button type="button" onClick={() => setSelected(null)} aria-label="Đóng chi tiết">×</button></div><dl><div><dt>Mã môn</dt><dd>{selected.course_id}</dd></div><div><dt>Tên môn</dt><dd>{show(selected.course_name)}</dd></div><div><dt>Trọng số</dt><dd>{show(selected.weight)}</dd></div><div><dt>Số tiết LT+BT</dt><dd>{show(selected.lt_bt)}</dd></div><div><dt>Số tiết BT</dt><dd>{show(selected.bt)}</dd></div><div><dt>Số tiết TN</dt><dd>{show(selected.tn)}</dd></div></dl><div className="crud-competency"><div className="crud-head-actions"><button type="button" className="crud-btn" onClick={() => setEditing(selected)}>Sửa môn học</button><button type="button" className="crud-btn" onClick={() => setDeleting(selected)}>Xoá</button></div></div></section></div>}
    {editing !== undefined && <CourseForm course={editing} onClose={() => setEditing(undefined)} onSaved={saved} />}
    {deleting && <ConfirmDialog title={`Xoá môn ${deleting.course_id}?`} message={<>Môn <b>{deleting.course_name}</b> sẽ bị xoá khỏi cơ sở dữ liệu. Nếu môn còn lớp học phần hoặc giảng viên được gán, hệ thống sẽ chặn và báo lý do.</>} onClose={() => setDeleting(null)} onConfirm={async () => {
      await api(`/api/courses/${encodeURIComponent(deleting.course_id)}`, { method: 'DELETE' })
      saved(`Đã xoá môn ${deleting.course_id}`)
    }} />}
    {toast}
  </div>
}
