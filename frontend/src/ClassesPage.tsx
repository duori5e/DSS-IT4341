import { useEffect, useMemo, useState } from 'react'
import './classes.css'
import { api } from './api'
import ClassForm, { type ClassRecord } from './ClassForm'
import { ConfirmDialog, RowActions, useToast } from './crud-ui'


const demoClasses: ClassRecord[] = [
  { class_id: '167647', term: '20252', course_id: 'IT1014', notes: null, session_no: 1, day: '2', time: '1505-1730', period: 'Chiều', weeks: '25-36,40-43', room: 'C7-115', requires_lab: null, registered_count: 94, max_capacity: 100, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '167699', term: '20252', course_id: 'IT1016', notes: null, session_no: 1, day: '3', time: '0645-0910', period: 'Sáng', weeks: '26-42', room: 'D3-5-201', requires_lab: null, registered_count: 157, max_capacity: 160, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '166698', term: '20252', course_id: 'IT1110', notes: null, session_no: 1, day: '4', time: '1410-1730', period: 'Chiều', weeks: '25-33,37-43', room: 'D5-403', requires_lab: null, registered_count: 113, max_capacity: 120, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '167025', term: '20252', course_id: 'IT1130', notes: null, session_no: 1, day: '4', time: '0825-1005', period: 'Sáng', weeks: '25,27,32,34,36,38,40,42', room: 'D5-101', requires_lab: null, registered_count: 153, max_capacity: 180, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '167854', term: '20252', course_id: 'IT2030', notes: null, session_no: 1, day: '6', time: '0645-1005', period: 'Sáng', weeks: '25-32,34-42', room: 'C7-113', requires_lab: null, registered_count: 52, max_capacity: 50, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '167155', term: '20252', course_id: 'IT3011', notes: null, session_no: 1, day: '2', time: '1230-1455', period: 'Chiều', weeks: '26-42', room: 'D3-401', requires_lab: null, registered_count: 164, max_capacity: 190, status: 'Điều chỉnh ĐK', class_type: 'LT+BT', management_code: null },
  { class_id: '164907', term: '20251', course_id: 'IT1108', notes: null, session_no: 1, day: '6', time: '1230-1455', period: 'Chiều', weeks: '3-19', room: 'C7-203', requires_lab: null, registered_count: 50, max_capacity: 50, status: 'Đăng ký', class_type: 'LT+BT', management_code: null },
  { class_id: '153214', term: '20241', course_id: 'IT1108', notes: null, session_no: 1, day: '5', time: '1230-1455', period: 'Chiều', weeks: '2-13,16-19', room: 'GĐ-B1', requires_lab: null, registered_count: 206, max_capacity: 200, status: 'Đang xếp TKB', class_type: 'LT+BT', management_code: null },
  { class_id: '744370', term: '20241', course_id: 'IT1130', notes: null, session_no: 1, day: '2', time: '1230-1730', period: 'Chiều', weeks: '3,4,5,6,7', room: 'B1-202', requires_lab: null, registered_count: 0, max_capacity: 37, status: 'Kết thúc ĐK', class_type: 'TN', management_code: null },
  { class_id: '753208', term: '20242', course_id: 'IT1016', notes: null, session_no: 1, day: '5', time: '0645-1145', period: 'Sáng', weeks: '31,33,36,38,42', room: 'B1-201', requires_lab: null, registered_count: 0, max_capacity: 37, status: 'Huỷ lớp', class_type: 'TN', management_code: null },
]

const PAGE_SIZE = 8

function display(value: string | number | null | undefined) {
  return value === null || value === undefined || value === '' ? '—' : String(value)
}

function formatTime(value: string | null) {
  if (!value) return 'Chưa có giờ học'
  const match = value.match(/^(\d{2})(\d{2})-(\d{2})(\d{2})$/)
  return match ? `${match[1]}:${match[2]}–${match[3]}:${match[4]}` : value
}

function formatDay(value: string | null) {
  if (!value) return 'Chưa có thứ học'
  return value === '8' ? 'Chủ nhật' : `Thứ ${value}`
}

function statusTone(status: string | null) {
  if (!status) return 'neutral'
  if (/huỷ|hủy/i.test(status)) return 'danger'
  if (/đăng ký/i.test(status)) return 'blue'
  if (/điều chỉnh/i.test(status)) return 'teal'
  return 'neutral'
}

async function getClasses(signal?: AbortSignal): Promise<ClassRecord[]> {
  const response = await fetch('/api/classes/?limit=5000', { signal })
  if (!response.ok) throw new Error(`Máy chủ trả về lỗi ${response.status}`)
  const payload: unknown = await response.json()
  if (!Array.isArray(payload)) throw new Error('Dữ liệu lớp học không đúng định dạng')
  return payload as ClassRecord[]
}

export default function ClassesPage() {
  const [classes, setClasses] = useState<ClassRecord[]>(demoClasses)
  const [source, setSource] = useState<'loading' | 'demo' | 'live'>('loading')
  const [sourceMessage, setSourceMessage] = useState('')
  const [query, setQuery] = useState('')
  const [term, setTerm] = useState('all')
  const [status, setStatus] = useState('all')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<ClassRecord | null>(null)
  const [editing, setEditing] = useState<ClassRecord | null | undefined>(undefined)
  const [deleting, setDeleting] = useState<ClassRecord | null>(null)
  const [toast, showToast] = useToast()
  const canEdit = source === 'live' || (source === 'demo' && sourceMessage.startsWith('Cơ sở dữ liệu'))

  function saved(message: string) {
    setEditing(undefined)
    setSelected(null)
    showToast(message)
    void load()
  }

  async function load(signal?: AbortSignal) {
    setSource('loading')
    try {
      const result = await getClasses(signal)
      if (result.length === 0) {
        setClasses(demoClasses)
        setSource('demo')
        setSourceMessage('Cơ sở dữ liệu hiện chưa có lớp học. Đang hiển thị dữ liệu mẫu để xem giao diện.')
      } else {
        setClasses(result)
        setSource('live')
        setSourceMessage('')
      }
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      setClasses(demoClasses)
      setSource('demo')
      setSourceMessage('Chưa kết nối được dữ liệu lớp học. Đang hiển thị dữ liệu mẫu để xem giao diện.')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!selected) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setSelected(null)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [selected])

  const terms = useMemo(() => [...new Set(classes.map((item) => item.term).filter((item): item is string => Boolean(item)))].sort().reverse(), [classes])
  const statuses = useMemo(() => [...new Set(classes.map((item) => item.status).filter((item): item is string => Boolean(item)))].sort(), [classes])
  const filtered = useMemo(() => classes.filter((item) => {
    const keyword = query.trim().toLocaleLowerCase('vi')
    const searchMatch = !keyword || [item.class_id, item.course_id, item.room, item.management_code].some((field) => String(field ?? '').toLocaleLowerCase('vi').includes(keyword))
    return searchMatch && (term === 'all' || item.term === term) && (status === 'all' || item.status === status)
  }), [classes, query, term, status])
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const visible = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
  const activeCount = classes.filter((item) => !/huỷ|hủy/i.test(item.status ?? '')).length
  const courseCount = new Set(classes.map((item) => item.course_id).filter(Boolean)).size

  function changeQuery(value: string) { setQuery(value); setPage(1) }
  function changeTerm(value: string) { setTerm(value); setPage(1) }
  function changeStatus(value: string) { setStatus(value); setPage(1) }

  return (
    <div className="classes-page">
      {source !== 'live' && <div className="data-notice" role="status"><span className="notice-dot" /><div><strong>{source === 'loading' ? 'Đang kiểm tra dữ liệu' : 'Dữ liệu minh họa'}</strong><span>{source === 'loading' ? 'Đang kết nối với hệ thống lớp học…' : sourceMessage}</span></div><button type="button" onClick={() => void load()} disabled={source === 'loading'}>Tải lại dữ liệu</button></div>}

      <div className="classes-summary" aria-label="Tóm tắt lớp học">
        <div className="summary-item"><span>Tổng số lớp</span><strong>{classes.length.toLocaleString('vi-VN')}</strong><small>Trong dữ liệu đang xem</small></div>
        <div className="summary-item"><span>Lớp chưa hủy</span><strong>{activeCount.toLocaleString('vi-VN')}</strong><small>Không gồm lớp hủy</small></div>
        <div className="summary-item"><span>Môn học</span><strong>{courseCount.toLocaleString('vi-VN')}</strong><small>Có lớp trong danh sách</small></div>
      </div>

      <section className="classes-section" aria-labelledby="class-list-title">
        <div className="classes-section-head"><div><h2 id="class-list-title">Danh sách lớp học phần</h2><p>Tra cứu lịch học và thông tin từng lớp</p></div><div className="crud-head-actions"><span className="record-count">{filtered.length.toLocaleString('vi-VN')} lớp</span><button type="button" className="crud-btn primary" onClick={() => setEditing(null)} disabled={!canEdit} title={canEdit ? undefined : 'Cần kết nối backend để thêm lớp'}>+ Thêm lớp</button></div></div>
        <div className="class-filters">
          <label className="search-field"><span className="sr-only">Tìm lớp, mã môn hoặc phòng</span><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="10.8" cy="10.8" r="6.5" /><path d="m16 16 5 5" /></svg><input value={query} onChange={(event) => changeQuery(event.target.value)} placeholder="Tìm mã lớp, môn học, phòng..." /></label>
          <label className="filter-field"><span className="sr-only">Lọc theo học kỳ</span><select value={term} onChange={(event) => changeTerm(event.target.value)}><option value="all">Tất cả học kỳ</option>{terms.map((value) => <option value={value} key={value}>Học kỳ {value}</option>)}</select></label>
          <label className="filter-field"><span className="sr-only">Lọc theo trạng thái</span><select value={status} onChange={(event) => changeStatus(event.target.value)}><option value="all">Tất cả trạng thái</option>{statuses.map((value) => <option value={value} key={value}>{value}</option>)}</select></label>
        </div>

        <div className="class-table-wrap"><table className="class-table"><thead><tr><th scope="col">Mã lớp</th><th scope="col">Mã môn</th><th scope="col">Học kỳ</th><th scope="col">Lịch học</th><th scope="col">Phòng</th><th scope="col">Sĩ số</th><th scope="col">Trạng thái</th><th scope="col"><span className="sr-only">Thao tác</span></th></tr></thead><tbody>{visible.map((item) => <tr key={item.class_id}><td><button className="class-id-button" type="button" onClick={() => setSelected(item)}>{item.class_id}</button><span className="class-subtype">{display(item.class_type)}</span></td><td className="course-code">{display(item.course_id)}</td><td>{display(item.term)}</td><td><span className="schedule-primary">{formatDay(item.day)} · {formatTime(item.time)}</span><span className="schedule-secondary">Tuần {display(item.weeks)}</span></td><td>{display(item.room)}</td><td>{display(item.registered_count)} / {display(item.max_capacity)}</td><td><span className={`status-pill ${statusTone(item.status)}`}>{display(item.status)}</span></td><td><div className="crud-row-actions"><button className="detail-button" type="button" onClick={() => setSelected(item)}>Chi tiết</button>{canEdit && source === 'live' && <RowActions onEdit={() => setEditing(item)} onDelete={() => setDeleting(item)} />}</div></td></tr>)}</tbody></table>{filtered.length === 0 && <div className="empty-classes"><strong>Không tìm thấy lớp phù hợp</strong><span>Thử từ khóa hoặc bộ lọc khác.</span><button type="button" onClick={() => { changeQuery(''); changeTerm('all'); changeStatus('all') }}>Xóa bộ lọc</button></div>}</div>

        <div className="table-footer"><span>{filtered.length ? `Hiển thị ${(page - 1) * PAGE_SIZE + 1}–${Math.min(page * PAGE_SIZE, filtered.length)} trong ${filtered.length.toLocaleString('vi-VN')} lớp` : 'Không có kết quả'}</span><div className="pagination"><button type="button" onClick={() => setPage((value) => Math.max(1, value - 1))} disabled={page === 1} aria-label="Trang trước">‹</button><span>Trang {page} / {totalPages}</span><button type="button" onClick={() => setPage((value) => Math.min(totalPages, value + 1))} disabled={page === totalPages} aria-label="Trang sau">›</button></div></div>
      </section>

      {selected && <div className="detail-backdrop" onClick={() => setSelected(null)}><section className="class-detail" role="dialog" aria-modal="true" aria-labelledby="detail-title" onClick={(event) => event.stopPropagation()}><div className="detail-top"><div><span>THÔNG TIN LỚP HỌC</span><h2 id="detail-title">Lớp {selected.class_id}</h2><p>Môn {display(selected.course_id)} · Học kỳ {display(selected.term)}</p></div><button type="button" aria-label="Đóng chi tiết" onClick={() => setSelected(null)}>×</button></div><div className="detail-body"><div className="detail-highlight"><span className={`status-pill ${statusTone(selected.status)}`}>{display(selected.status)}</span><span>{display(selected.class_type)}</span></div><h3>Lịch học cố định</h3><dl><div><dt>Thứ học</dt><dd>{formatDay(selected.day)}</dd></div><div><dt>Giờ học</dt><dd>{formatTime(selected.time)}</dd></div><div><dt>Tuần học</dt><dd>{display(selected.weeks)}</dd></div><div><dt>Phiên học</dt><dd>{display(selected.session_no)}</dd></div><div><dt>Buổi</dt><dd>{display(selected.period)}</dd></div><div><dt>Phòng học</dt><dd>{display(selected.room)}</dd></div></dl><h3>Thông tin bổ sung</h3><dl><div><dt>Đã đăng ký / Tối đa</dt><dd>{display(selected.registered_count)} / {display(selected.max_capacity)}</dd></div><div><dt>Yêu cầu phòng lab</dt><dd>{display(selected.requires_lab)}</dd></div><div><dt>Mã quản lý</dt><dd>{display(selected.management_code)}</dd></div><div><dt>Ghi chú</dt><dd>{display(selected.notes)}</dd></div></dl>{source === 'live' && <div className="crud-head-actions" style={{ marginTop: 22 }}><button type="button" className="crud-btn" onClick={() => setEditing(selected)}>Sửa lớp</button><button type="button" className="crud-btn" onClick={() => setDeleting(selected)}>Xoá lớp</button></div>}</div></section></div>}
    {editing !== undefined && <ClassForm record={editing} defaultTerm={term === 'all' ? '20261' : term} onClose={() => setEditing(undefined)} onSaved={saved} />}
      {deleting && <ConfirmDialog title={`Xoá lớp ${deleting.class_id}?`} message={<>Lớp <b>{deleting.class_id}</b> ({display(deleting.course_id)}, học kỳ {display(deleting.term)}) và toàn bộ lịch học của lớp sẽ bị xoá. Nếu lớp đã có giảng viên được phân công, hệ thống sẽ chặn và báo lý do.</>} onClose={() => setDeleting(null)} onConfirm={async () => {
        await api(`/api/classes/${encodeURIComponent(deleting.class_id)}`, { method: 'DELETE' })
        saved(`Đã xoá lớp ${deleting.class_id}`)
      }} />}
      {toast}
    </div>
  )
}
