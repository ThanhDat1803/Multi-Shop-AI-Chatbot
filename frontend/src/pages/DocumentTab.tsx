import { useCallback, useEffect, useRef, useState, type DragEvent } from "react";
import { ApiError } from "../api/client";
import {
  deleteDocumentApi,
  getDocumentDetailApi,
  listDocumentsApi,
  reprocessDocumentApi,
  uploadDocumentApi,
} from "../api/endpoints";
import { ConfirmModal } from "../components/ConfirmModal";
import { UploadIcon } from "../components/Icons";
import { Pagination } from "../components/Pagination";
import { DocumentStatusBadge } from "../components/StatusBadge";
import type { DocumentDetail, DocumentItem, DocumentStatus } from "../types";
import { formatDateTime, formatFileSize } from "../utils/format";

const PAGE_SIZE = 10;

export function DocumentTab({ storeId }: { storeId: number }) {
  const [items, setItems] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<DocumentStatus | "">("");
  const [loading, setLoading] = useState(true);

  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [detailDoc, setDetailDoc] = useState<DocumentDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadDocuments = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const res = await listDocumentsApi(storeId, {
        page,
        page_size: PAGE_SIZE,
        search: search.trim() || undefined,
        status: statusFilter,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      if (!silent) {
        setNotice({
          type: "error",
          text: err instanceof ApiError ? err.message : "Không thể tải danh sách tài liệu.",
        });
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, [storeId, page, search, statusFilter]);

  useEffect(() => {
    setPage(1);
  }, [storeId]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  // Tu dong cap nhat trang thai khi co tai lieu dang xu ly
  useEffect(() => {
    const hasProcessing = items.some((doc) => doc.status === "PROCESSING");
    if (!hasProcessing) return;
    const timer = window.setInterval(() => {
      void loadDocuments(true);
    }, 2500);
    return () => window.clearInterval(timer);
  }, [items, loadDocuments]);

  async function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    setNotice(null);
    setUploading(true);
    try {
      for (const file of Array.from(fileList)) {
        await uploadDocumentApi(storeId, file);
      }
      setNotice({
        type: "success",
        text: "Đã tải tệp lên thành công. Hệ thống đang trích xuất nội dung ở nền.",
      });
      setPage(1);
      await loadDocuments();
    } catch (err) {
      setNotice({
        type: "error",
        text: err instanceof ApiError ? err.message : "Tải tệp lên thất bại.",
      });
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  function onDragOver(e: DragEvent) {
    e.preventDefault();
    setDragging(true);
  }

  function onDragLeave(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    void handleFiles(e.dataTransfer.files);
  }

  async function handleViewDetail(doc: DocumentItem) {
    setDetailLoading(true);
    setDetailDoc({ ...doc, chunks: [] });
    try {
      const detail = await getDocumentDetailApi(storeId, doc.id);
      setDetailDoc(detail);
    } catch (err) {
      setDetailDoc(null);
      setNotice({
        type: "error",
        text: err instanceof ApiError ? err.message : "Không thể tải chi tiết tài liệu.",
      });
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleReprocess(doc: DocumentItem) {
    setNotice(null);
    try {
      await reprocessDocumentApi(storeId, doc.id);
      setNotice({
        type: "success",
        text: `Đã gửi yêu cầu xử lý lại tệp "${doc.file_name}".`,
      });
      await loadDocuments();
    } catch (err) {
      setNotice({
        type: "error",
        text: err instanceof ApiError ? err.message : "Không thể xử lý lại tài liệu.",
      });
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await deleteDocumentApi(storeId, deleteTarget.id);
      setDeleteTarget(null);
      setNotice({ type: "success", text: "Đã xóa tài liệu và toàn bộ đoạn kiến thức liên quan." });
      await loadDocuments();
    } catch (err) {
      setNotice({
        type: "error",
        text: err instanceof ApiError ? err.message : "Không thể xóa tài liệu.",
      });
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      {notice && (
        <div className={`alert ${notice.type === "success" ? "alert-success" : "alert-error"}`}>
          {notice.text}
        </div>
      )}

      <div
        className={`dropzone${dragging ? " dragging" : ""}`}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.xlsx"
          multiple
          hidden
          onChange={(e) => void handleFiles(e.target.files)}
        />
        <div style={{ color: "var(--primary)" }}>
          <UploadIcon size={32} />
        </div>
        <div className="dropzone-title">
          {uploading ? "Đang tải tệp lên..." : "Kéo thả tệp vào đây hoặc nhấn để chọn tệp"}
        </div>
        <div className="dropzone-hint">
          Hỗ trợ PDF có lớp chữ, DOCX, TXT, XLSX • Tối đa 10 MB mỗi tệp (không hỗ trợ PDF scan/OCR)
        </div>
      </div>

      <div className="card">
        <div className="toolbar">
          <div className="toolbar-group">
            <input
              type="search"
              className="input search-input"
              placeholder="Tìm theo tên tệp..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            <select
              className="select select-inline"
              style={{ minWidth: 160 }}
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as DocumentStatus | "");
                setPage(1);
              }}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="COMPLETED">Hoàn tất</option>
              <option value="PROCESSING">Đang xử lý</option>
              <option value="FAILED">Lỗi</option>
            </select>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => void loadDocuments()}
          >
            Làm mới
          </button>
        </div>

        <div className="table-wrap">
          {loading ? (
            <div className="loading-state">Đang tải danh sách tài liệu...</div>
          ) : items.length === 0 ? (
            <div className="empty-state">Cửa hàng chưa có tài liệu nào được tải lên.</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Tên tệp</th>
                  <th>Loại</th>
                  <th>Dung lượng</th>
                  <th>Số đoạn</th>
                  <th>Trạng thái</th>
                  <th>Tải lên lúc</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {items.map((doc) => (
                  <tr key={doc.id}>
                    <td>
                      <div className="cell-primary">{doc.file_name}</div>
                      {doc.status === "FAILED" && doc.error_message && (
                        <div className="cell-sub" style={{ color: "var(--danger-text)" }}>
                          {doc.error_message}
                        </div>
                      )}
                    </td>
                    <td>
                      <span className="badge badge-neutral" style={{ textTransform: "uppercase" }}>
                        {doc.file_type}
                      </span>
                    </td>
                    <td style={{ whiteSpace: "nowrap" }}>{formatFileSize(doc.size)}</td>
                    <td>{doc.chunk_count}</td>
                    <td>
                      <DocumentStatusBadge status={doc.status} />
                    </td>
                    <td style={{ whiteSpace: "nowrap", fontSize: 12, color: "var(--text-light)" }}>
                      {formatDateTime(doc.created_at)}
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-soft btn-sm"
                          onClick={() => void handleViewDetail(doc)}
                        >
                          Xem
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => void handleReprocess(doc)}
                        >
                          Xử lý lại
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger-outline btn-sm"
                          onClick={() => setDeleteTarget(doc)}
                        >
                          Xóa
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <Pagination
          page={page}
          totalPages={totalPages}
          total={total}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
        />
      </div>

      {detailDoc && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal modal-lg">
            <div className="modal-header">
              <div>
                <h3 className="modal-title">{detailDoc.file_name}</h3>
                <div className="cell-sub">
                  {detailDoc.file_type.toUpperCase()} • {formatFileSize(detailDoc.size)} •{" "}
                  {detailDoc.chunk_count} đoạn kiến thức
                </div>
              </div>
              <button
                type="button"
                className="modal-close"
                onClick={() => setDetailDoc(null)}
                aria-label="Đóng"
              >
                ×
              </button>
            </div>
            <div className="modal-body">
              {detailDoc.status === "FAILED" && detailDoc.error_message && (
                <div className="alert alert-error">{detailDoc.error_message}</div>
              )}
              {detailLoading ? (
                <div className="loading-state">Đang tải nội dung trích xuất...</div>
              ) : detailDoc.chunks.length === 0 ? (
                <div className="empty-state">Chưa có đoạn văn bản nào được trích xuất.</div>
              ) : (
                detailDoc.chunks.map((chunk) => (
                  <div key={chunk.id} className="chunk-card">
                    <div className="chunk-meta">
                      <strong>Đoạn #{chunk.chunk_index + 1}</strong>
                      {chunk.page_number !== null && (
                        <span className="badge badge-info">Trang {chunk.page_number}</span>
                      )}
                      {chunk.sheet_name && (
                        <span className="badge badge-warning">Sheet: {chunk.sheet_name}</span>
                      )}
                    </div>
                    <p className="chunk-content">{chunk.content}</p>
                  </div>
                ))
              )}
            </div>
            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setDetailDoc(null)}
              >
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Xác nhận xóa tài liệu"
        message={`Xóa tài liệu "${deleteTarget?.file_name ?? ""}" sẽ xóa vĩnh viễn toàn bộ các đoạn kiến thức đã trích xuất từ tệp này.`}
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
