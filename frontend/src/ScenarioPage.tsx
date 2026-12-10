import { useEffect, useMemo, useRef, useState } from 'react'
import { api } from './api'
import { ConfirmDialog, useToast } from './crud-ui'
import './catalog.css'
import './scenario.css'

type EligibleLecturer = { lecturer_id: string; teaching_count: number; role: string | null }
type ClassSession = {
  session_no: number
  day: number
  start_minute: number
  end_minute: number
  weeks: number[]
  session_periods: number
  period: string | null
  room: string | null
}
type ScenarioClass = {
  class_id: string
  term: string | null
  course_id: string | null
  day: string | null
  time: string | null
  period: string | null
  room: string | null
  sessions: ClassSession[]
  eligible_lecturers: EligibleLecturer[]
}
type ScenarioResponse = { scenario_name: string; total_classes: number; data: ScenarioClass[] }
type Assignment = {
  class_id: string
  course_id: string
  lecturer_id: string
  lecturer_name: string
  teaching_load: number
  role: string
  is_fixed: boolean
}
type RunResult = {
  best_fitness: number
  generations_run: number
  stop_reason: string
  role_suitability: number
  load_balance: number
  assignments: Assignment[]
}
type RunStatus = 'queued' | 'running' | 'completed' | 'failed'
type RunResponse = { run_id: string; term: string; status: RunStatus; result: RunResult | null; error: string | null }
type LecturerInfo = { lecturer_id: string; lecture_name: string | null }

const INPUT_PAGE_SIZE = 10
const RESULT_PAGE_SIZE = 12
const POLL_MS = 1500
const statusLabel: Record<RunStatus, string> = { queued: 'Đang chờ', running: 'Đang chạy', completed: 'Hoàn tất', failed: 'Thất bại' }

const dayName = (day: number | string | null) => {
  if (day === null || day === '') return '—'
  return String(day) === '8' ? 'CN' : `T${day}`
}
const clock = (minute: number) => `${String(Math.floor(minute / 60)).padStart(2, '0')}:${String(minute % 60).padStart(2, '0')}`

function scheduleText(item: ScenarioClass) {
  if (item.sessions.length) return item.sessions.map((s) => `${dayName(s.day)} ${clock(s.start_minute)}–${clock(s.end_minute)}`).join(' · ')
  if (item.day || item.time) return `${dayName(item.day)} ${item.time ?? ''}`.trim()
  return 'Chưa có lịch'
}

function roomText(item: ScenarioClass) {
  const rooms = [...new Set(item.sessions.map((s) => s.room).filter(Boolean))]
  return rooms.length ? rooms.join(', ') : item.room || '—'
}

async function readError(response: Response) {
  try {
    const body: unknown = await response.json()
    const detail = (body as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((d) => (d as { msg?: string }).msg).filter(Boolean).join('; ')
  } catch { /* body không phải JSON */ }
  return `Máy chủ trả về lỗi ${response.status}`
}

function roleTone(role: string) {
  let hash = 0
  for (const ch of role) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0
  return `tone-${hash % 5}`
}

function loadLevel(ratio: number) {
  return ratio >= 0.85 ? 'high' : ratio >= 0.6 ? 'mid' : ''
}

function Pager({ page, total, onChange }: { page: number; total: number; onChange: (page: number) => void }) {
  return <div><button type="button" disabled={page === 1} onClick={() => onChange(page - 1)} aria-label="Trang trước">‹</button><span>Trang {page} / {total}</span><button type="button" disabled={page === total} onClick={() => onChange(page + 1)} aria-label="Trang sau">›</button></div>
}

function downloadCsv(rows: Assignment[], term: string) {
  const header = ['Mã lớp', 'Mã môn', 'Mã GV', 'Tên giảng viên', 'Vai trò', 'Tải giảng', 'Cố định']
  const escape = (value: string | number | boolean) => `"${String(value).replace(/"/g, '""')}"`
  const lines = rows.map((r) => [r.class_id, r.course_id, r.lecturer_id, r.lecturer_name, r.role, r.teaching_load, r.is_fixed ? 'Có' : 'Không'].map(escape).join(','))
  const blob = new Blob(['﻿' + [header.map(escape).join(','), ...lines].join('\n')], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `phan-cong-${term}.csv`
  link.click()
  URL.revokeObjectURL(url)
}

export default function ScenarioPage() {
  const [termInput, setTermInput] = useState('20261')
  const [term, setTerm] = useState('20261')
  const [classes, setClasses] = useState<ScenarioClass[]>([])
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [loadError, setLoadError] = useState('')
  const [names, setNames] = useState<Record<string, string>>({})

  const [query, setQuery] = useState('')
  const [onlyMissing, setOnlyMissing] = useState(false)
  const [inputPage, setInputPage] = useState(1)
  const [fixed, setFixed] = useState<Record<string, string>>({})

  const [populationSize, setPopulationSize] = useState(20)
  const [maxGenerations, setMaxGenerations] = useState(20)
  const [seed, setSeed] = useState('42')

  const [run, setRun] = useState<RunResponse | null>(null)
  const [runError, setRunError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const pollTimer = useRef<number | undefined>(undefined)
  const [confirmSave, setConfirmSave] = useState(false)
  const [toast, showToast] = useToast()

  const [resultView, setResultView] = useState<'classes' | 'lecturers'>('classes')
  const [resultQuery, setResultQuery] = useState('')
  const [resultPage, setResultPage] = useState(1)

  useEffect(() => {
    const controller = new AbortController()
    setLoadState('loading')
    setLoadError('')
    fetch(`/api/dss/scenario-inputs?term=${encodeURIComponent(term)}`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error(await readError(response))
        return response.json() as Promise<ScenarioResponse>
      })
      .then((payload) => {
        setClasses(payload.data)
        setFixed({})
        setInputPage(1)
        setLoadState('ready')
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setClasses([])
        setLoadState('error')
        setLoadError(error instanceof Error ? error.message : 'Không thể tải dữ liệu')
      })
    return () => controller.abort()
  }, [term])

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/lecturers/?limit=500', { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : []))
      .then((list: LecturerInfo[]) => setNames(Object.fromEntries(list.map((l) => [l.lecturer_id, l.lecture_name ?? '']))))
      .catch(() => undefined)
    return () => controller.abort()
  }, [])

  useEffect(() => () => window.clearTimeout(pollTimer.current), [])

  const lecturerCount = useMemo(() => new Set(classes.flatMap((c) => c.eligible_lecturers.map((l) => l.lecturer_id))).size, [classes])
  const missingCount = useMemo(() => classes.filter((c) => c.eligible_lecturers.length === 0).length, [classes])
  const fixedCount = Object.keys(fixed).length

  const filteredInputs = useMemo(() => {
    const keyword = query.trim().toLocaleLowerCase('vi')
    return classes.filter((c) => {
      if (onlyMissing && c.eligible_lecturers.length > 0) return false
      if (!keyword) return true
      return [c.class_id, c.course_id, roomText(c)].some((v) => String(v ?? '').toLocaleLowerCase('vi').includes(keyword))
    })
  }, [classes, query, onlyMissing])
  const inputPages = Math.max(1, Math.ceil(filteredInputs.length / INPUT_PAGE_SIZE))
  const visibleInputs = filteredInputs.slice((inputPage - 1) * INPUT_PAGE_SIZE, inputPage * INPUT_PAGE_SIZE)

  const lecturerLabel = (id: string) => (names[id] ? `${names[id]} (${id})` : id)

  function setFixedFor(classId: string, lecturerId: string) {
    setFixed((current) => {
      const next = { ...current }
      if (lecturerId) next[classId] = lecturerId
      else delete next[classId]
      return next
    })
  }

  function poll(runId: string) {
    window.clearTimeout(pollTimer.current)
    fetch(`/api/dss/runs/${runId}`)
      .then(async (response) => {
        if (!response.ok) throw new Error(await readError(response))
        return response.json() as Promise<RunResponse>
      })
      .then((data) => {
        setRun(data)
        if (data.status === 'queued' || data.status === 'running') pollTimer.current = window.setTimeout(() => poll(runId), POLL_MS)
        if (data.status === 'completed') { setResultPage(1); setResultQuery('') }
      })
      .catch((error: unknown) => setRunError(error instanceof Error ? error.message : 'Mất kết nối khi theo dõi lượt chạy'))
  }

  async function startRun() {
    setSubmitting(true)
    setRunError('')
    try {
      const body = {
        term,
        fixed_assignments: fixed,
        population_size: populationSize,
        max_generations: maxGenerations,
        random_seed: seed.trim() === '' ? null : Number(seed),
      }
      const response = await fetch('/api/dss/runs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      if (response.status === 409) {
        const conflict = (await response.json()) as { detail?: { run_id?: string } }
        const runId = conflict.detail?.run_id
        setRunError('Đang có một lượt chạy khác. Đang theo dõi lượt đó.')
        if (runId) poll(runId)
        return
      }
      if (!response.ok) throw new Error(await readError(response))
      const data = (await response.json()) as RunResponse
      setRun(data)
      poll(data.run_id)
    } catch (error) {
      setRunError(error instanceof Error ? error.message : 'Không gửi được yêu cầu chạy')
    } finally {
      setSubmitting(false)
    }
  }

  const running = run?.status === 'queued' || run?.status === 'running'
  const result = run?.status === 'completed' ? run.result : null

  const filteredAssignments = useMemo(() => {
    if (!result) return []
    const keyword = resultQuery.trim().toLocaleLowerCase('vi')
    if (!keyword) return result.assignments
    return result.assignments.filter((a) => [a.class_id, a.course_id, a.lecturer_id, a.lecturer_name].some((v) => v.toLocaleLowerCase('vi').includes(keyword)))
  }, [result, resultQuery])

  const lecturerLoads = useMemo(() => {
    if (!result) return []
    const map = new Map<string, { lecturer_id: string; lecturer_name: string; classes: number; load: number }>()
    for (const a of result.assignments) {
      const entry = map.get(a.lecturer_id) ?? { lecturer_id: a.lecturer_id, lecturer_name: a.lecturer_name, classes: 0, load: 0 }
      entry.classes += 1
      entry.load += a.teaching_load
      map.set(a.lecturer_id, entry)
    }
    const keyword = resultQuery.trim().toLocaleLowerCase('vi')
    return [...map.values()]
      .filter((l) => !keyword || [l.lecturer_id, l.lecturer_name].some((v) => v.toLocaleLowerCase('vi').includes(keyword)))
      .sort((a, b) => b.load - a.load)
  }, [result, resultQuery])
  const maxLoad = Math.max(1, ...lecturerLoads.map((l) => l.load))

  const resultRows = resultView === 'classes' ? filteredAssignments.length : lecturerLoads.length
  const resultPages = Math.max(1, Math.ceil(resultRows / RESULT_PAGE_SIZE))
  const sliceStart = (resultPage - 1) * RESULT_PAGE_SIZE

  function keepAsFixed() {
    if (!result) return
    setFixed(Object.fromEntries(result.assignments.map((a) => [a.class_id, a.lecturer_id])))
  }

  return <div className="catalog-page">
    <div className="scenario-summary">
      <div><span>Lớp cần phân công</span><strong>{classes.length.toLocaleString('vi-VN')}</strong><small>Học kỳ {term}</small></div>
      <div><span>Giảng viên đủ điều kiện</span><strong>{lecturerCount.toLocaleString('vi-VN')}</strong><small>Xuất hiện trong ít nhất một lớp</small></div>
      <div className={missingCount ? 'warn' : ''}><span>Lớp chưa có GV phù hợp</span><strong>{missingCount.toLocaleString('vi-VN')}</strong><small>GA không xếp được các lớp này</small></div>
      <div><span>Phân công cố định</span><strong>{fixedCount.toLocaleString('vi-VN')}</strong><small>Giữ nguyên khi chạy GA</small></div>
    </div>

    <section className="catalog-section" aria-labelledby="run-config-title">
      <div className="catalog-section-head"><div><h2 id="run-config-title">Cấu hình lượt chạy</h2><p>Chọn học kỳ và tham số giải thuật di truyền</p></div></div>
      <form className="scenario-config" onSubmit={(event) => { event.preventDefault(); if (termInput.trim() && termInput.trim() !== term) setTerm(termInput.trim()) }}>
        <label><span>Học kỳ</span><div className="scenario-inline"><input value={termInput} onChange={(e) => setTermInput(e.target.value)} placeholder="VD: 20261" /><button type="submit" className="scenario-ghost" disabled={loadState === 'loading'}>Tải</button></div></label>
        <label><span>Kích thước quần thể</span><input type="number" min={3} max={100} value={populationSize} onChange={(e) => setPopulationSize(Number(e.target.value))} /><small>3 – 100</small></label>
        <label><span>Số thế hệ tối đa</span><input type="number" min={0} max={200} value={maxGenerations} onChange={(e) => setMaxGenerations(Number(e.target.value))} /><small>0 – 200</small></label>
        <label><span>Random seed</span><input type="number" min={0} value={seed} onChange={(e) => setSeed(e.target.value)} placeholder="Để trống = ngẫu nhiên" /><small>Giữ seed để kết quả lặp lại được</small></label>
      </form>
      <div className="scenario-actions">
        <button type="button" className="scenario-primary" onClick={() => void startRun()} disabled={submitting || running || loadState !== 'ready' || classes.length === 0}>{running ? 'Đang chạy…' : 'Chạy phân công'}</button>
        {fixedCount > 0 && <button type="button" className="scenario-ghost" onClick={() => setFixed({})} disabled={running}>Bỏ {fixedCount} phân công cố định</button>}
        {run && <span className={`scenario-status ${run.status}`}><i />{statusLabel[run.status]}{running && ' · cập nhật mỗi 1,5 giây'}</span>}
      </div>
      {runError && <div className="catalog-alert" role="alert"><strong>Lượt chạy</strong><span>{runError}</span></div>}
      {run?.status === 'failed' && <div className="catalog-alert" role="alert"><strong>GA không tìm được phương án</strong><span>{run.error ?? 'Không rõ nguyên nhân'}</span></div>}
    </section>

    {result && <section className="catalog-section" aria-labelledby="result-title">
      <div className="catalog-section-head"><div><h2 id="result-title">Phương án phân công</h2><p>Kết quả xem trước, chưa ghi vào cơ sở dữ liệu</p></div><div className="scenario-head-actions"><button type="button" onClick={keepAsFixed}>Giữ làm phân công cố định</button><button type="button" className="crud-btn primary" onClick={() => setConfirmSave(true)}>Lưu vào CSDL</button><button type="button" onClick={() => downloadCsv(result.assignments, run!.term)}>Xuất CSV</button></div></div>
      <div className="scenario-metrics">
        <div><span>Fitness tốt nhất</span><strong>{result.best_fitness.toFixed(4)}</strong></div>
        <div><span>Phù hợp vai trò</span><strong>{result.role_suitability.toFixed(4)}</strong></div>
        <div><span>Cân bằng tải</span><strong>{result.load_balance.toFixed(4)}</strong></div>
        <div><span>Số thế hệ đã chạy</span><strong>{result.generations_run}</strong><small>{result.stop_reason}</small></div>
      </div>
      <div className="catalog-toolbar">
        <div className="scenario-tabs" role="tablist">
          <button type="button" role="tab" aria-selected={resultView === 'classes'} className={resultView === 'classes' ? 'active' : ''} onClick={() => { setResultView('classes'); setResultPage(1) }}>Theo lớp</button>
          <button type="button" role="tab" aria-selected={resultView === 'lecturers'} className={resultView === 'lecturers' ? 'active' : ''} onClick={() => { setResultView('lecturers'); setResultPage(1) }}>Theo giảng viên</button>
        </div>
        <label><span className="catalog-sr-only">Tìm trong kết quả</span><input value={resultQuery} onChange={(e) => { setResultQuery(e.target.value); setResultPage(1) }} placeholder="Tìm lớp, môn, giảng viên..." /></label>
      </div>
      {resultView === 'lecturers' && <div className="scenario-legend"><span><i />Dưới 60% tải cao nhất</span><span><i className="mid" />60–85%</span><span><i className="high" />Trên 85%</span></div>}
      <div className="catalog-table-wrap">
        {resultView === 'classes' ? <table className="catalog-table"><thead><tr><th scope="col">Mã lớp</th><th scope="col">Mã môn</th><th scope="col">Giảng viên</th><th scope="col">Vai trò</th><th scope="col">Tải giảng</th><th scope="col">Nguồn</th></tr></thead><tbody>
          {filteredAssignments.slice(sliceStart, sliceStart + RESULT_PAGE_SIZE).map((a) => <tr key={a.class_id}><td className="catalog-code">{a.class_id}</td><td>{a.course_id}</td><td><span className="catalog-name">{a.lecturer_name || a.lecturer_id}</span><div className="scenario-sub">{a.lecturer_id}</div></td><td>{a.role ? <span className={`scenario-badge ${roleTone(a.role)}`}>{a.role}</span> : '—'}</td><td>{a.teaching_load.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}</td><td>{a.is_fixed ? <span className="scenario-badge fixed">Cố định</span> : <span className="scenario-badge">GA</span>}</td></tr>)}
        </tbody></table> : <table className="catalog-table"><thead><tr><th scope="col">Giảng viên</th><th scope="col">Số lớp</th><th scope="col">Tổng tải</th><th scope="col" className="scenario-bar-col">Phân bố tải</th></tr></thead><tbody>
          {lecturerLoads.slice(sliceStart, sliceStart + RESULT_PAGE_SIZE).map((l) => <tr key={l.lecturer_id}><td><span className="catalog-name">{l.lecturer_name || l.lecturer_id}</span><div className="scenario-sub">{l.lecturer_id}</div></td><td>{l.classes}</td><td>{l.load.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}</td><td className="scenario-bar-col"><div className="scenario-bar"><i className={loadLevel(l.load / maxLoad)} style={{ width: `${(l.load / maxLoad) * 100}%` }} /></div></td></tr>)}
        </tbody></table>}
        {resultRows === 0 && <div className="catalog-empty"><strong>Không có kết quả</strong><span>Thử từ khóa khác.</span></div>}
      </div>
      <div className="catalog-footer"><span>{resultRows.toLocaleString('vi-VN')} {resultView === 'classes' ? 'lớp' : 'giảng viên'}</span><Pager page={resultPage} total={resultPages} onChange={setResultPage} /></div>
    </section>}

    <section className="catalog-section" aria-labelledby="inputs-title">
      <div className="catalog-section-head"><div><h2 id="inputs-title">Đầu vào kịch bản</h2><p>Lớp, lịch học và giảng viên đủ điều kiện. Chọn giảng viên để cố định phân công.</p></div></div>
      <div className="catalog-toolbar">
        <label><span className="catalog-sr-only">Tìm lớp</span><input value={query} onChange={(e) => { setQuery(e.target.value); setInputPage(1) }} placeholder="Tìm mã lớp, mã môn, phòng..." /></label>
        <label className="scenario-check"><input type="checkbox" checked={onlyMissing} onChange={(e) => { setOnlyMissing(e.target.checked); setInputPage(1) }} /> Chỉ lớp chưa có GV phù hợp</label>
      </div>
      {loadState === 'error' && <div className="catalog-alert" role="alert"><strong>Không tải được đầu vào DSS</strong><span>{loadError}. Kiểm tra FastAPI ở cổng 8000 rồi thử lại.</span></div>}
      <div className="catalog-table-wrap"><table className="catalog-table"><thead><tr><th scope="col">Mã lớp</th><th scope="col">Mã môn</th><th scope="col">Lịch học</th><th scope="col">Phòng</th><th scope="col">GV đủ ĐK</th><th scope="col">Cố định giảng viên</th></tr></thead><tbody>
        {visibleInputs.map((c) => <tr key={c.class_id} className={fixed[c.class_id] ? 'scenario-fixed-row' : ''}>
          <td className="catalog-code">{c.class_id}</td>
          <td>{c.course_id ?? '—'}</td>
          <td className="scenario-wrap">{scheduleText(c)}</td>
          <td>{roomText(c)}</td>
          <td>{c.eligible_lecturers.length ? c.eligible_lecturers.length : <span className="scenario-badge danger">0</span>}</td>
          <td><select className="scenario-select" value={fixed[c.class_id] ?? ''} disabled={!c.eligible_lecturers.length || running} onChange={(e) => setFixedFor(c.class_id, e.target.value)} aria-label={`Cố định giảng viên cho lớp ${c.class_id}`}>
            <option value="">Để GA chọn</option>
            {c.eligible_lecturers.map((l) => <option key={l.lecturer_id} value={l.lecturer_id}>{lecturerLabel(l.lecturer_id)}{l.role ? ` · ${l.role}` : ''}{` · đã dạy ${l.teaching_count}`}</option>)}
          </select></td>
        </tr>)}
      </tbody></table>
        {loadState === 'loading' && <div className="catalog-empty"><strong>Đang tải dữ liệu…</strong></div>}
        {loadState === 'ready' && filteredInputs.length === 0 && <div className="catalog-empty"><strong>Không có lớp nào</strong><span>{classes.length ? 'Thử bỏ bộ lọc hoặc đổi từ khóa.' : `Học kỳ ${term} chưa có lớp trong cơ sở dữ liệu.`}</span></div>}
      </div>
      <div className="catalog-footer"><span>{filteredInputs.length.toLocaleString('vi-VN')} lớp</span><Pager page={inputPage} total={inputPages} onChange={setInputPage} /></div>
    </section>
    {confirmSave && result && run && <ConfirmDialog title={`Lưu phương án kỳ ${run.term}?`} confirmLabel="Lưu phương án" message={<>{result.assignments.length} phân công sẽ được ghi vào bảng <b>class_lectures</b>. Phân công cũ của các lớp này sẽ bị thay thế. Sau khi lưu có thể sửa từng dòng ở trang Phân công.</>} onClose={() => setConfirmSave(false)} onConfirm={async () => {
      const saved = await api<{ saved: number; replaced: number }>('/api/assignments/bulk', { method: 'POST', json: { term: run.term, assignments: result.assignments.map((a) => ({ class_id: a.class_id, lecturer_id: a.lecturer_id })) } })
      showToast(`Đã lưu ${saved.saved} phân công (thay ${saved.replaced} dòng cũ)`)
    }} />}
    {toast}
  </div>
}
