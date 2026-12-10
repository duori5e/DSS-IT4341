import { useEffect, useState, type ReactNode } from 'react'
import ClassesPage from './ClassesPage'
import LecturersPage from './LecturersPage'
import CoursesPage from './CoursesPage'
import ScenarioPage from './ScenarioPage'
import AssignmentsPage from './AssignmentsPage'

type PageId = 'overview' | 'classes' | 'lecturers' | 'courses' | 'scenario' | 'assignments'
type IconName = 'grid' | 'calendar' | 'users' | 'book' | 'layers' | 'check' | 'menu' | 'chevron' | 'arrow'

const pages: { id: PageId; label: string; icon: IconName; description: string }[] = [
  { id: 'overview', label: 'Tổng quan', icon: 'grid', description: 'Không gian làm việc và dữ liệu phân công' },
  { id: 'classes', label: 'Lớp học', icon: 'calendar', description: 'Xem danh sách lớp, thời gian và phòng học' },
  { id: 'lecturers', label: 'Giảng viên', icon: 'users', description: 'Thông tin giảng viên và năng lực giảng dạy' },
  { id: 'courses', label: 'Môn học', icon: 'book', description: 'Các môn học đang có trong hệ thống' },
  { id: 'scenario', label: 'Kịch bản DSS', icon: 'layers', description: 'Chạy giải thuật di truyền để phân công giảng viên cho từng lớp' },
  { id: 'assignments', label: 'Phân công', icon: 'check', description: 'Phân công chính thức: lưu từ GA, gán và sửa tay' },
]

const apiPaths: Partial<Record<PageId, string>> = {
  classes: 'GET /api/classes/',
  lecturers: 'GET /api/lecturers/',
  courses: 'GET /api/courses/',
  scenario: 'GET /api/dss/scenario-inputs',
}

function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  const paths: Record<IconName, ReactNode> = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M7 3v4M17 3v4M3 10h18" /></>,
    users: <><circle cx="9" cy="8" r="3" /><path d="M3 20v-1a6 6 0 0 1 12 0v1H3ZM17 5a3 3 0 0 1 0 6M17 15a5 5 0 0 1 4 5" /></>,
    book: <><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v18H6.5A2.5 2.5 0 0 1 4 17.5v-13ZM4 17.5A2.5 2.5 0 0 1 6.5 15H20" /><path d="M8 7h8" /></>,
    check: <><rect x="3" y="4" width="18" height="17" rx="2" /><path d="m8 12.5 2.5 2.5L16 9.5" /></>,
    layers: <><path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5" /></>,
    menu: <path d="M4 6h16M4 12h16M4 18h16" />,
    chevron: <path d="m9 18 6-6-6-6" />,
    arrow: <path d="M5 12h14m-6-6 6 6-6 6" />,
  }

  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function readPageFromHash(): PageId {
  const page = window.location.hash.slice(1)
  return pages.find((item) => item.id === page)?.id ?? 'overview'
}

export default function App() {
  const [activePage, setActivePage] = useState<PageId>(readPageFromHash)
  const [menuOpen, setMenuOpen] = useState(false)
  const currentPage = pages.find((page) => page.id === activePage)!

  useEffect(() => {
    const onHashChange = () => setActivePage(readPageFromHash())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  function navigate(page: PageId) {
    window.location.hash = page
    setActivePage(page)
    setMenuOpen(false)
  }

  return (
    <div className="app-shell">
      <button className={`mobile-overlay ${menuOpen ? 'visible' : ''}`} type="button" aria-label="Đóng menu" tabIndex={menuOpen ? 0 : -1} onClick={() => setMenuOpen(false)} />
      <aside className={`sidebar ${menuOpen ? 'open' : ''}`} aria-label="Điều hướng chính">
        <div className="brand">
          <div className="brand-logos"><img src="/hust-logo.png" alt="Đại học Bách khoa Hà Nội" className="brand-hust" /><img src="/soict-badge.png" alt="Trường CNTT&TT – SoICT" className="brand-soict" /></div>
          <div><div className="brand-name">SoICT Scheduler</div><div className="brand-caption">Decision Support System</div></div>
        </div>

        <div className="sidebar-section-label">KHÔNG GIAN LÀM VIỆC</div>
        <nav className="sidebar-nav" aria-label="Các màn hình">
          {pages.map((page) => (
            <button key={page.id} type="button" className={`nav-item ${activePage === page.id ? 'active' : ''}`} aria-current={activePage === page.id ? 'page' : undefined} onClick={() => navigate(page.id)}>
              <Icon name={page.icon} size={19} />
              <span>{page.label}</span>
              {activePage === page.id && <Icon name="chevron" size={16} />}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer"><span className="footer-dot" /> Hệ thống hỗ trợ phân công giảng dạy</div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <button className="menu-button" type="button" aria-label="Mở menu" aria-expanded={menuOpen} onClick={() => setMenuOpen(true)}><Icon name="menu" /></button>
          <div className="breadcrumb"><span>Không gian làm việc</span><Icon name="chevron" size={15} /><strong>{currentPage.label}</strong></div>
          <span className="topbar-tag">SoICT · DSS</span>
        </header>

        <main className="content" id="main-content">
          <div className="page-heading"><div><div className="eyebrow">SOICT SCHEDULER</div><h1>{currentPage.label}</h1><p>{currentPage.description}</p></div></div>

          {activePage === 'overview' ? (
            <div className="overview-content">
              <div className="intro-panel"><div className="intro-copy"><span className="intro-label">BẮT ĐẦU TỪ ĐÂY</span><h2>Quản lý dữ liệu giảng dạy<br />trong một không gian.</h2><p>Quản lý lớp học, môn học, giảng viên; chạy giải thuật di truyền để đề xuất phân công rồi lưu thành phân công chính thức.</p><button className="primary-button" type="button" onClick={() => navigate('classes')}>Xem lớp học <Icon name="arrow" size={18} /></button></div><div className="intro-art" aria-hidden="true"><div className="art-circle art-circle-one" /><div className="art-circle art-circle-two" /><div className="art-card art-card-back" /><div className="art-card art-card-front"><div className="art-line short" /><div className="art-line" /><div className="art-line medium" /><div className="art-row"><i /><i /><i /></div></div></div></div>
              <div className="section-heading"><div><h2>Khám phá hệ thống</h2><p>Các khu vực chính của ứng dụng</p></div></div>
              <div className="feature-grid">{pages.filter((page) => page.id !== 'overview').map((page) => <button type="button" className="feature-card" key={page.id} onClick={() => navigate(page.id)}><span className="feature-icon"><Icon name={page.icon} size={22} /></span><span className="feature-title">{page.label}</span><span className="feature-description">{page.description}</span><span className="feature-link">Mở màn hình <Icon name="arrow" size={16} /></span></button>)}</div>
            </div>
          ) : activePage === 'classes' ? (
            <ClassesPage />
          ) : activePage === 'lecturers' ? (
            <LecturersPage />
          ) : activePage === 'courses' ? (
            <CoursesPage />
          ) : activePage === 'scenario' ? (
            <ScenarioPage />
          ) : activePage === 'assignments' ? (
            <AssignmentsPage />
          ) : (
            <section className="workspace-panel" aria-labelledby="workspace-title"><div className="workspace-icon"><Icon name={currentPage.icon} size={26} /></div><h2 id="workspace-title">Không gian {currentPage.label.toLowerCase()}</h2><p>Khung màn hình đã sẵn sàng. Dữ liệu và các thao tác của phần này sẽ được bổ sung ở bước tiếp theo.</p><code>{apiPaths[activePage]}</code></section>
          )}
        </main>
      </div>
    </div>
  )
}
