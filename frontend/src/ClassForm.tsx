import { useEffect, useState } from 'react'
import { api, errorText, numOrNull, orNull } from './api'
import { Field, FormError, Modal, RowActions } from './crud-ui'

export type ClassSession = {
  session_no: number
  day: number
  start_minute: number
  end_minute: number
  weeks: number[]
  session_periods: number
  period: string | null
  room: string | null
}

export type ClassRecord = {
  class_id: string
  term: string | null
  course_id: string | null
  notes: string | null
  session_no: string | number | null
  day: string | null
  time: string | null
  period: string | null
  weeks: string | null
  room: string | null
  requires_lab: string | null
  registered_count: string | number | null
  max_capacity: string | number | null
  status: string | null
  class_type: string | null
  management_code: string | null
  sessions?: ClassSession[]
}

type SessionDraft = { day: string; start: string; end: string; weeks: string; periods: string; period: string; room: string }

const toClock = (minute: number) => `${String(Math.floor(minute / 60)).padStart(2, '0')}:${String(minute % 60).padStart(2, '0')}`
const fromClock = (value: string) => {
  const match = value.match(/^(\d{1,2}):(\d{2})$/)
  return match ? Number(match[1]) * 60 + Number(match[2]) : NaN
}

/** "25-28,30,32-33" → [25,26,27,28,30,32,33]; trả null nếu sai cú pháp. */
export function parseWeeks(text: string): number[] | null {
  const weeks = new Set<number>()
  for (const part of text.split(',').map((p) => p.trim()).filter(Boolean)) {
    const range = part.match(/^(\d+)\s*-\s*(\d+)$/)
    if (range) {
      const [from, to] = [Number(range[1]), Number(range[2])]
      if (from < 1 || to < from) return null
      for (let w = from; w <= to; w += 1) weeks.add(w)
    } else if (/^\d+$/.test(part) && Number(part) >= 1) weeks.add(Number(part))
    else return null
  }
  return weeks.size ? [...weeks].sort((a, b) => a - b) : null
}

/** [25,26,27,30] → "25-27,30" */
export function formatWeeks(weeks: number[]) {
  const sorted = [...weeks].sort((a, b) => a - b)
  const parts: string[] = []
  for (let i = 0; i < sorted.length; i += 1) {
    let j = i
    while (j + 1 < sorted.length && sorted[j + 1] === sorted[j] + 1) j += 1
    parts.push(i === j ? String(sorted[i]) : `${sorted[i]}-${sorted[j]}`)
    i = j
  }
  return parts.join(',')
}

const emptySession = (): SessionDraft => ({ day: '2', start: '06:45', end: '09:10', weeks: '', periods: '', period: 'Sáng', room: '' })

function draftsFrom(record: ClassRecord | null): SessionDraft[] {
  if (!record) return [emptySession()]
  if (record.sessions?.length) {
    return record.sessions.map((s) => ({
      day: String(s.day), start: toClock(s.start_minute), end: toClock(s.end_minute), weeks: formatWeeks(s.weeks),
      periods: String(s.session_periods), period: s.period ?? '', room: s.room ?? '',
    }))
  }
  // Lớp cũ chỉ có lịch dạng chuỗi (day="2", time="0645-0910"): chuyển thành một buổi để sửa tiếp.
  const time = record.time?.match(/^(\d{2})(\d{2})-(\d{2})(\d{2})$/)
  return [{
    day: record.day ?? '2',
    start: time ? `${time[1]}:${time[2]}` : '',
    end: time ? `${time[3]}:${time[4]}` : '',
    weeks: record.weeks ?? '',
    periods: '',
    period: record.period ?? '',
    room: record.room ?? '',
  }]
}

const DAYS = [['2', 'Thứ 2'], ['3', 'Thứ 3'], ['4', 'Thứ 4'], ['5', 'Thứ 5'], ['6', 'Thứ 6'], ['7', 'Thứ 7'], ['8', 'Chủ nhật']]
const s = (value: string | number | null | undefined) => (value === null || value === undefined ? '' : String(value))

export default function ClassForm({ record, defaultTerm, onClose, onSaved }: {
  record: ClassRecord | null
  defaultTerm?: string
  onClose: () => void
  onSaved: (message: string) => void
}) {
  const editing = record !== null
  const [form, setForm] = useState({
    class_id: record?.class_id ?? '',
    term: record?.term ?? defaultTerm ?? '',
    course_id: record?.course_id ?? '',
    class_type: record?.class_type ?? '',
    status: record?.status ?? '',
    registered_count: s(record?.registered_count),
    max_capacity: s(record?.max_capacity),
    requires_lab: record?.requires_lab ?? '',
    management_code: record?.management_code ?? '',
    notes: record?.notes ?? '',
  })
  const [sessions, setSessions] = useState<SessionDraft[]>(() => draftsFrom(record))
  const [courses, setCourses] = useState<{ course_id: string; course_name: string | null }[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { api<typeof courses>('/api/courses/?limit=5000').then(setCourses).catch(() => undefined) }, [])

  const set = (key: keyof typeof form) => (event: { target: { value: string } }) => setForm({ ...form, [key]: event.target.value })
  const setSession = (index: number, key: keyof SessionDraft, value: string) => setSessions(sessions.map((d, i) => (i === index ? { ...d, [key]: value } : d)))

  function buildSessions(): ClassSession[] | string {
    const result: ClassSession[] = []
    for (const [index, d] of sessions.entries()) {
      const label = `Buổi ${index + 1}`
      const start = fromClock(d.start)
      const end = fromClock(d.end)
      if (Number.isNaN(start) || Number.isNaN(end)) return `${label}: nhập giờ bắt đầu và kết thúc (HH:MM)`
      if (end <= start) return `${label}: giờ kết thúc phải sau giờ bắt đầu`
      const weeks = parseWeeks(d.weeks)
      if (!weeks) return `${label}: tuần học không hợp lệ (VD: 25-33,37-43)`
      // Mặc định: 1 tiết ≈ 50 phút (45 phút học + 5 phút nghỉ), VD 06:45–09:10 = 3 tiết.
      const periods = d.periods.trim() ? Number(d.periods) : Math.max(1, Math.round((end - start) / 50))
      if (!Number.isInteger(periods) || periods < 1) return `${label}: số tiết phải là số nguyên dương`
      result.push({ session_no: index + 1, day: Number(d.day), start_minute: start, end_minute: end, weeks, session_periods: periods, period: orNull(d.period), room: orNull(d.room) })
    }
    return result
  }

  async function save() {
    if (!form.class_id.trim()) return setError('Nhập mã lớp')
    if (!form.term.trim()) return setError('Nhập học kỳ')
    const courseId = form.course_id.trim().split(' ')[0]
    if (!courseId) return setError('Chọn mã môn')
    if (!form.max_capacity.trim() || Number(form.max_capacity) <= 0) return setError('Sĩ số tối đa phải lớn hơn 0 (GA dùng để tính tải giảng)')
    const built = buildSessions()
    if (typeof built === 'string') return setError(built)
    const body = {
      term: form.term.trim(), course_id: courseId, class_type: orNull(form.class_type), status: orNull(form.status),
      registered_count: numOrNull(form.registered_count) ?? 0, max_capacity: Number(form.max_capacity),
      requires_lab: orNull(form.requires_lab), management_code: orNull(form.management_code), notes: orNull(form.notes),
      sessions: built,
    }
    setBusy(true)
    setError('')
    try {
      if (editing) await api(`/api/classes/${encodeURIComponent(record.class_id)}`, { method: 'PUT', json: body })
      else await api('/api/classes/', { method: 'POST', json: { class_id: form.class_id.trim(), ...body } })
      onSaved(editing ? `Đã cập nhật lớp ${form.class_id}` : `Đã thêm lớp ${form.class_id}`)
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return <Modal wide title={editing ? `Sửa lớp ${record.class_id}` : 'Thêm lớp học phần'} eyebrow="LỚP HỌC PHẦN" onClose={onClose} onSubmit={() => void save()} footer={<>
    <button type="button" className="crud-btn" onClick={onClose}>Huỷ</button>
    <button type="submit" className="crud-btn primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu'}</button>
  </>}>
    <Field label="Mã lớp" required hint={editing ? 'Khoá chính, không đổi được' : undefined}><input value={form.class_id} onChange={set('class_id')} disabled={editing} autoFocus={!editing} /></Field>
    <Field label="Học kỳ" required hint="VD: 20261"><input value={form.term} onChange={set('term')} /></Field>
    <Field label="Mã môn" required span={2}>
      <input list="class-form-courses" value={form.course_id} onChange={set('course_id')} placeholder="Gõ mã hoặc tên môn…" />
      <datalist id="class-form-courses">{courses.map((c) => <option key={c.course_id} value={`${c.course_id} ${c.course_name ?? ''}`.trim()} />)}</datalist>
    </Field>
    <Field label="Loại lớp" hint="VD: LT+BT, TN"><input value={form.class_type} onChange={set('class_type')} /></Field>
    <Field label="Trạng thái" hint="VD: Đăng ký, Điều chỉnh ĐK"><input value={form.status} onChange={set('status')} /></Field>
    <Field label="Đã đăng ký"><input type="number" min={0} value={form.registered_count} onChange={set('registered_count')} /></Field>
    <Field label="Sĩ số tối đa" required><input type="number" min={1} value={form.max_capacity} onChange={set('max_capacity')} /></Field>
    <Field label="Yêu cầu phòng lab"><input value={form.requires_lab} onChange={set('requires_lab')} /></Field>
    <Field label="Mã quản lý"><input value={form.management_code} onChange={set('management_code')} /></Field>
    <Field label="Ghi chú" span={2}><textarea value={form.notes} onChange={set('notes')} /></Field>

    <div className="crud-section-title"><h3>Lịch học ({sessions.length} buổi/tuần)</h3><button type="button" className="crud-btn small" onClick={() => setSessions([...sessions, emptySession()])}>+ Thêm buổi</button></div>
    <p className="crud-hint">Tuần học ghi dạng khoảng, VD <code>25-33,37-43</code>. Để trống số tiết thì hệ thống tự tính theo thời lượng (50 phút/tiết). Đổi lịch xong, chạy lại GA để thấy phương án thay đổi.</p>
    <div className="crud-sessions">
      {sessions.map((d, index) => <div className="crud-session" key={index}>
        <label>Thứ<select value={d.day} onChange={(e) => setSession(index, 'day', e.target.value)}>{DAYS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label>Bắt đầu<input type="time" value={d.start} onChange={(e) => setSession(index, 'start', e.target.value)} /></label>
        <label>Kết thúc<input type="time" value={d.end} onChange={(e) => setSession(index, 'end', e.target.value)} /></label>
        <label>Tuần học<input value={d.weeks} onChange={(e) => setSession(index, 'weeks', e.target.value)} placeholder="25-33,37-43" /></label>
        <label>Số tiết<input type="number" min={1} value={d.periods} onChange={(e) => setSession(index, 'periods', e.target.value)} placeholder="auto" /></label>
        <label>Buổi<select value={d.period} onChange={(e) => setSession(index, 'period', e.target.value)}><option value="">—</option><option>Sáng</option><option>Chiều</option><option>Tối</option></select></label>
        <label>Phòng<input value={d.room} onChange={(e) => setSession(index, 'room', e.target.value)} placeholder="D3-301" /></label>
        <RowActions onDelete={sessions.length > 1 ? () => setSessions(sessions.filter((_, i) => i !== index)) : undefined} />
      </div>)}
    </div>
    {error && <FormError message={error} />}
  </Modal>
}
