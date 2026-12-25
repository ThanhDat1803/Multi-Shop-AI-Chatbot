# Tài liệu API

Tất cả endpoint có tiền tố `/api` đều yêu cầu header `Authorization: Bearer <access_token>` (trừ `POST /api/auth/login` và `GET /health`).

## Khuôn phản hồi lỗi chung
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Thông báo tiếng Việt mô tả lỗi",
    "details": null
  }
}
```

## Xác thực (`/api/auth`)
- `POST /api/auth/login` — Đăng nhập admin bằng `{ username, password }`, trả `access_token`, `expires_in`, `admin`.
- `GET /api/auth/me` — Lấy thông tin tài khoản admin hiện tại.

## Tổng quan (`/api/dashboard`)
- `GET /api/dashboard/summary?store_id=` — Số liệu tổng quan, trạng thái hệ thống (`database`, `gemini_configured`, `gemini_model` — không bao giờ lộ khóa API), hoạt động 7 ngày UTC gần nhất.

## Cửa hàng (`/api/stores`)
- `GET /api/stores?page=1&page_size=20&search=&status=` — Danh sách cửa hàng (chưa xóa mềm), phân trang.
- `POST /api/stores` — Tạo cửa hàng mới.
- `GET /api/stores/{store_id}` — Chi tiết cửa hàng.
- `PUT /api/stores/{store_id}` / `PATCH /api/stores/{store_id}` — Cập nhật cửa hàng.
- `DELETE /api/stores/{store_id}` — Xóa mềm cửa hàng (`deleted_at`).

## Tài liệu (`/api/stores/{store_id}/documents`)
- `POST` (`multipart/form-data`, trường `file`) — Upload PDF/DOCX/TXT/XLSX ≤ 10 MB, xử lý nền, trả `202`.
- `GET` — Danh sách có phân trang, lọc `status` và `search`.
- `GET /{document_id}` — Chi tiết tài liệu kèm danh sách `chunks`.
- `GET /{document_id}/status` — Trạng thái xử lý, lý do lỗi, số chunk.
- `POST /{document_id}/reprocess` — Xóa chunk cũ và xử lý lại ở nền (`202`).
- `DELETE /{document_id}` — Xóa tài liệu, xóa cascade toàn bộ chunk và xóa tệp trên đĩa.

## Kiến thức thủ công
Mọi route đều yêu cầu và cô lập dữ liệu theo `store_id`:
- `GET/POST /api/stores/{store_id}/faqs`, `GET/PUT/PATCH/DELETE /{faq_id}`
- `GET/POST /api/stores/{store_id}/products`, `GET/PUT/PATCH/DELETE /{product_id}` (hỗ trợ lọc `category`, `status`, `search`; `price` là số nguyên VND)
- `GET/POST /api/stores/{store_id}/policies`, `GET/PUT/PATCH/DELETE /{policy_id}`

## Chat & Lịch sử
- `POST /api/chat` — Body: `{ store_id, message, conversation_id?, channel? }`. Trả `answer`, `response_status` (`SUCCESS`/`NO_DATA`), `used_gemini`, `sources`, `conversation_id`.
- `GET /api/stores/{store_id}/conversations?page=1&page_size=20&channel=&search=` — Danh sách hội thoại của cửa hàng.
- `GET /api/stores/{store_id}/conversations/{conversation_id}` — Toàn bộ tin nhắn kèm nguồn tham khảo đã lưu.
- `DELETE /api/stores/{store_id}/conversations/{conversation_id}` — Xóa hội thoại và toàn bộ tin nhắn/nguồn liên quan.
