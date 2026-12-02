# DSS-IT4341 — Hệ thống Hỗ trợ Ra quyết định Phân công Giảng dạy (SoICT Scheduler)

Hệ thống quản lý dữ liệu đào tạo và hỗ trợ xếp lịch giảng dạy cho Viện CNTT&TT (SoICT). Phần Backend sử dụng **FastAPI**, **SQLAlchemy** và **PostgreSQL**, tích hợp công cụ tự động chuẩn hóa và nạp dữ liệu từ Excel.

## Yêu cầu hệ thống
- **Python 3.11+** (khuyến nghị dùng `venv` hoặc [Miniconda](https://docs.conda.io/en/latest/miniconda.html))
- **PostgreSQL** & **pgAdmin**

## Cấu trúc thư mục chính
```text
DSS-IT4341/
├── .env.example          # File mẫu cấu hình biến môi trường
├── requirements.txt      # Danh sách thư viện Python cần thiết
├── README.md
└── backend/
    ├── main.py           # Điểm khởi chạy FastAPI & cấu hình CORS
    ├── data/             # Dữ liệu đầu vào dạng Excel (.xlsx)
    ├── database/         # Kết nối DB, định nghĩa Models & script seed_data.py
    ├── schemas/          # Pydantic schemas kiểm duyệt dữ liệu API
    ├── crud/             # Xử lý truy vấn cơ sở dữ liệu
    ├── routers/          # Định nghĩa các endpoints REST API
    └── ga/               # Thuật toán tối ưu phân công
```

---

## Hướng dẫn cài đặt & chạy Backend

### 1. Clone dự án và di chuyển vào thư mục gốc
```bash
git clone https://github.com/duori5e/DSS-IT4341.git
cd DSS-IT4341
```

### 2. Tạo môi trường ảo và cài đặt thư viện
Chọn một trong hai cách dưới đây để thiết lập môi trường Python:

* **Cách 1: Dùng Python `venv` (Khuyến nghị)**
  ```bash
  python -m venv venv
  # Windows:
  venv\Scripts\activate
  # macOS / Linux:
  source venv/bin/activate

  pip install -r requirements.txt
  ```

* **Cách 2: Dùng Conda / Miniconda**
  ```bash
  conda create -n course python=3.11
  conda activate course
  pip install -r requirements.txt
  ```

### 3. Cấu hình Cơ sở dữ liệu & Biến môi trường
1. Mở **pgAdmin**, tạo một database trống mới và đặt tên là **`DSS`**.
2. Ngay tại thư mục gốc **`DSS-IT4341/`**, copy file `.env.example` thành file `.env`:
   ```bash
   # Windows (Command Prompt):
   copy .env.example .env
   # macOS / Linux / Git Bash:
   cp .env.example .env
   ```
3. Mở file `.env` vừa tạo và cập nhật chuỗi kết nối PostgreSQL theo tài khoản trên máy:
   ```env
   DATABASE_URL=postgresql+psycopg://TEN_DANG_NHAP:MAT_KHAU@localhost:5432/DSS
   CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
   ```

### 4. Khởi tạo Schema (Migration) và Nạp dữ liệu (Seed Data)
Di chuyển vào thư mục `backend`:
```bash
cd backend
```

* **Trường hợp 1: Thiết lập trên Database mới hoàn toàn (Khuyến nghị)**
  Chạy migration để Alembic tự động khởi tạo toàn bộ cấu trúc bảng và khóa ngoại:
  ```bash
  alembic upgrade head
  ```

* **Trường hợp 2: Database đang dùng từ phiên bản trước**
  Với database đã được Alembic quản lý, cập nhật lên migration mới nhất:
  ```bash
  alembic upgrade head
  ```
  Với database tạo thủ công, đối chiếu schema và dùng `alembic stamp <revision>` với phiên bản khớp schema thực tế trước khi chạy `alembic upgrade head`.

* **Nạp dữ liệu mẫu vào PostgreSQL.** Script giữ dữ liệu lịch sử từ Excel và nạp lớp, buổi học kỳ `20261` cùng quan hệ giảng viên–học phần từ CSV đã tiền xử lý. Có thể chạy lại để bổ sung dữ liệu mẫu còn thiếu:
  ```bash
  python -X utf8 database/seed_data.py
  ```
  *(Khi Terminal thông báo `-> Hoàn tất đồng bộ dữ liệu vào PostgreSQL!`, quá trình thiết lập dữ liệu đã hoàn tất).*

### 5. Khởi chạy API Server
Tại thư mục `backend`, khởi động server FastAPI:

```bash
uvicorn main:app --reload
```
Khi Terminal hiện dòng `Application startup complete.`, có thể truy cập giao diện kiểm thử API (**Swagger UI**) tại địa chỉ:
- **Swagger UI:** http://127.0.0.1:8000/docs

### 6. Tích hợp màn hình phân công DSS

1. Gọi `GET /api/dss/scenario-inputs?term=20261` để lấy các lớp, danh sách buổi học và giảng viên đủ điều kiện. `GET /api/classes/?term=20261` dùng cùng dữ liệu và có phân trang.
2. Gọi `POST /api/dss/runs` để chạy GA. Ví dụ body chạy thử nhanh:
   ```json
   {"term":"20261","population_size":6,"max_generations":3}
   ```
   Có thể gửi thêm `fixed_assignments` dưới dạng object ánh xạ mã lớp sang mã giảng viên. API trả `202` và `run_id` khi nhận yêu cầu, `422` khi đầu vào không hợp lệ, hoặc `409` kèm `detail.run_id` khi một lượt khác đang chạy.
3. Gọi `GET /api/dss/runs/{run_id}` định kỳ. Khi `status` là `completed`, dùng `result.assignments` để hiển thị phương án. Khi `status` là `failed`, hiển thị `error`.

`period` là chuỗi tên buổi. Để chỉnh lịch của lớp có nhiều buổi, gửi toàn bộ mảng `sessions` trong `PUT /api/classes/{class_id}`. `day` dùng `2` cho thứ Hai đến `8` cho Chủ nhật, giờ bắt đầu và kết thúc tính bằng phút từ `00:00`, và `weeks` là mảng số tuần. GA dùng lịch PostgreSQL tại thời điểm nhận yêu cầu và tính tải từ số tiết, số tuần và sĩ số tối đa.

Chạy một worker FastAPI khi tích hợp. Backend giữ tối đa 32 lượt chạy gần nhất trong bộ nhớ và xóa chúng khi tiến trình khởi động lại. Mỗi lượt trả về phương án để xem trước. Dữ liệu phân công lịch sử chỉ được nạp từ nguồn seed.
