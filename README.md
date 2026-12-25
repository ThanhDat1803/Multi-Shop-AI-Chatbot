# Multi-Shop AI Chatbot Knowledge Management Platform

Nền tảng quản trị tri thức đa cửa hàng chạy cục bộ trên Windows (PowerShell). Mỗi cửa hàng nạp dữ liệu riêng (tài liệu PDF có lớp chữ / DOCX / TXT / XLSX, FAQ, sản phẩm, chính sách) để chatbot trả lời khách qua giao diện Playground kèm nguồn tham khảo. Kênh Zalo OA được dự trù mở rộng về sau.

## Công nghệ sử dụng
- **Backend**: Python 3.13, FastAPI, SQLAlchemy 2, SQLite, Alembic, PyJWT, bcrypt, httpx, pytest.
- **Parser tài liệu**: `pypdf`, `python-docx`, `openpyxl` (không OCR, không vector search/RAG).
- **Frontend**: React 19, TypeScript, Vite (CSS thuần giao diện xanh dương, biểu đồ SVG).
- **AI**: Gemini REST API (mặc định `gemini-3.5-flash-lite`).

## Cấu trúc thư mục
```text
e:\AI-Chatbot\
├── .env.example
├── docs\                   # Tài liệu kiến trúc và API
├── backend\
│   ├── alembic.ini
│   ├── migrations\         # Alembic migrations
│   ├── storage\            # Nơi lưu file upload theo UUID (gitignore)
│   ├── app\
│   │   ├── core\           # Config, DB SQLite (FK ON), security, text normalize, errors, logging
│   │   ├── models\         # SQLAlchemy 2 models
│   │   ├── schemas\        # Pydantic v2 schemas
│   │   ├── services\       # Business logic, parsers, retrieval, Gemini, chat
│   │   ├── api\routes\     # FastAPI routes tiền tố /api
│   │   └── scripts\        # seed_admin.py, seed_demo.py
│   └── tests\              # Bộ kiểm thử pytest (auth, stores, docs, retrieval, chat, isolation)
└── frontend\
    └── src\                # React + TypeScript + Vite admin UI
```

## Hướng dẫn cài đặt và chạy local (Windows PowerShell)

### 1. Cấu hình biến môi trường
```powershell
Copy-Item e:\AI-Chatbot\.env.example e:\AI-Chatbot\.env
```
Mở `e:\AI-Chatbot\.env` và điền:
- `JWT_SECRET_KEY`: chuỗi ngẫu nhiên mạnh (tối thiểu 32 ký tự).
- `ADMIN_USERNAME` và `ADMIN_PASSWORD`: tài khoản quản trị đầu tiên.
- `GEMINI_API_KEY`: khóa Gemini API (để trống nếu chỉ muốn kiểm thử các ca DB/không có dữ liệu).
- `GEMINI_MODEL`: mặc định `gemini-3.5-flash-lite`.

> **Bảo mật**: Không bao giờ commit tệp `.env` hoặc khóa API thật vào Git.

### 2. Chạy Backend
```powershell
Set-Location e:\AI-Chatbot\backend
# (Nếu chưa tạo môi trường ảo)
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-dev.txt

# Chạy migration và tạo tài khoản admin
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.scripts.seed_admin

# (Tùy chọn) Nạp dữ liệu mẫu cho 2 cửa hàng: TechZone Quận 1 & Mộc Spa & Mỹ Phẩm
.\.venv\Scripts\python.exe -m app.scripts.seed_demo

# Khởi động API server (http://127.0.0.1:8000, Swagger tại /docs)
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

### 3. Chạy Frontend
Mở cửa sổ PowerShell thứ hai:
```powershell
Set-Location e:\AI-Chatbot\frontend
npm install
npm run dev
```
Truy cập giao diện quản trị tại `http://localhost:5173`.

## Kiểm thử
```powershell
# Backend pytest
Set-Location e:\AI-Chatbot\backend
.\.venv\Scripts\pytest.exe -v

# Frontend TypeScript & production build
Set-Location e:\AI-Chatbot\frontend
npm run build
```

## Tài liệu chi tiết
- [Kiến trúc hệ thống](docs/architecture.md)
- [Tài liệu API](docs/api.md)
