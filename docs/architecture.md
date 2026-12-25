# Kiến trúc hệ thống

## Tổng quan
**Multi-Shop AI Chatbot Knowledge Management Platform** là nền tảng quản trị tri thức đa cửa hàng chạy cục bộ trên Windows:
- **Backend**: FastAPI + SQLAlchemy 2 + SQLite (`PRAGMA foreign_keys=ON`) + Alembic + PyJWT + bcrypt + httpx.
- **Frontend**: React 19 + TypeScript + Vite (CSS thuần, biểu đồ SVG, proxy `/api` sang backend).
- **AI**: Gemini REST API (mặc định `gemini-3.5-flash-lite`), gọi trực tiếp bằng `httpx` với header `x-goog-api-key`.
- **Phạm vi**: Không dùng OCR, ảnh, PDF scan, RAG hay vector search. Kênh `ZALO` được thiết kế sẵn ở cột `conversations.channel` cho giai đoạn mở rộng sau.

## Thiết kế dữ liệu
- Mọi timestamp được lưu và trả về theo múi giờ **UTC** (`UTCDateTime`).
- `stores` hỗ trợ **xóa mềm** qua cột `deleted_at`.
- Mọi bảng thuộc cửa hàng đều có cột `store_id` (FK tới `stores.id`) và chỉ mục theo `store_id`:
  - `documents`, `knowledge_chunks` (`ON DELETE CASCADE` khi xóa `documents`), `faqs`, `products`, `policies`, `conversations` (`ON DELETE CASCADE` tới `messages` và `message_sources`).
- Tất cả các cột `normalized_*` được sinh tập trung qua hàm `app.core.text.normalize_text` (chữ thường, bỏ dấu kể cả `đ/Đ`, gom khoảng trắng, không bao giờ `null`).

## Luồng xử lý tài liệu
1. Kiểm tra tên file hiển thị (làm sạch đường dẫn, `..`, ký tự cấm, tên rỗng), allowlist phần mở rộng (`.pdf`, `.docx`, `.txt`, `.xlsx`), dung lượng ≤ 10 MB khi đọc theo khối, và nội dung thực (magic bytes / ZIP XML / UTF-8 không chứa byte NUL).
2. Lưu đĩa bằng tên UUID tự sinh (`stored_name`), tạo bản ghi `Document` trạng thái `PROCESSING`, trả HTTP `202`.
3. `BackgroundTasks` trích xuất nội dung (PDF có lớp chữ theo `page_number`, XLSX theo `sheet_name`, DOCX cả đoạn văn và bảng, TXT UTF-8-SIG), chia đoạn có chồng lấp (~800 ký tự, chồng lấp 120 ký tự), điền `normalized_content` và cập nhật `COMPLETED` hoặc `FAILED` kèm `error_message` tiếng Việt.

## Luồng truy xuất và chat
1. Xác thực `store_id` tồn tại (chưa xóa mềm) và kiểm tra `conversation_id` (nếu có) thuộc đúng `store_id`.
2. Truy xuất chỉ trong `store_id` đó (bản ghi `ACTIVE`, chunk thuộc tài liệu `COMPLETED`): loại cụm từ đệm & từ dừng tiếng Việt (giữ nguyên từ nghiệp vụ như `bảo hành`), khớp theo từ nguyên vẹn, chấm điểm & lọc ngưỡng liên quan (`1.8`).
3. Phân nhánh phản hồi:
   - **Không đủ nguồn liên quan** → trả đúng `"Hiện tại cửa hàng chưa có thông tin phù hợp để trả lời câu hỏi này"`, `response_status = NO_DATA`, **không gọi Gemini**, lưu 0 nguồn.
   - **Chỉ có nguồn sản phẩm (hoặc câu hỏi liệt kê sản phẩm)** → backend tự định dạng giá VND & tồn kho trực tiếp từ database, **không gọi Gemini**.
   - **Câu hỏi kết hợp / ngoài sản phẩm** → gửi dữ liệu DB đã lọc (kèm ID nguồn `P1`, `PL1`, `F1`, `C1`...) cho Gemini chỉ diễn đạt lại và trả JSON `{ "answer", "used_source_ids" }`. Chỉ lưu `MessageSource` cho các nguồn thực sự được dùng.
   - **Gemini lỗi / timeout / hết hạn mức** → ghi log đã che secret, trả thông báo tiếng Việt thân thiện, **không lưu câu trả lời giả**.
