import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../api/client";
import {
  deleteConversationApi,
  getConversationDetailApi,
  listConversationsApi,
  listStoresApi,
} from "../api/endpoints";
import { ConfirmModal } from "../components/ConfirmModal";
import { Pagination } from "../components/Pagination";
import { SourceList } from "../components/SourceList";
import { ResponseStatusBadge } from "../components/StatusBadge";
import type { Channel, ConversationDetail, ConversationSummary, Store } from "../types";
import { formatDateTime } from "../utils/format";

const PAGE_SIZE = 15;

export function ConversationsPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [selectedStoreId, setSelectedStoreId] = useState<number | null>(null);
  const [items, setItems] = useState<ConversationSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [channel, setChannel] = useState<Channel | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [activeConv, setActiveConv] = useState<ConversationDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<ConversationSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    listStoresApi({ page: 1, page_size: 100 })
      .then((res) => {
        setStores(res.items);
        if (res.items.length > 0) setSelectedStoreId(res.items[0].id);
      })
      .catch(() => {});
  }, []);

  const loadList = useCallback(async () => {
    if (!selectedStoreId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await listConversationsApi(selectedStoreId, {
        page,
        page_size: PAGE_SIZE,
        channel,
        search: search.trim() || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể tải lịch sử hội thoại.");
    } finally {
      setLoading(false);
    }
  }, [selectedStoreId, page, channel, search]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  async function openConversation(convId: number) {
    if (!selectedStoreId) return;
    setDetailLoading(true);
    try {
      const detail = await getConversationDetailApi(selectedStoreId, convId);
      setActiveConv(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể tải chi tiết hội thoại.");
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget || !selectedStoreId) return;
    setDeleting(true);
    try {
      await deleteConversationApi(selectedStoreId, deleteTarget.id);
      if (activeConv?.id === deleteTarget.id) setActiveConv(null);
      setDeleteTarget(null);
      await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể xóa hội thoại.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Lịch sử hội thoại</h1>
          <p className="page-subtitle">
            Xem lại toàn bộ cuộc trò chuyện theo từng cửa hàng kèm nguồn tham khảo đã sử dụng
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select select-inline"
            aria-label="Chọn cửa hàng"
            value={selectedStoreId ?? ""}
            disabled={stores.length === 0}
            onChange={(e) => {
              setSelectedStoreId(e.target.value ? Number(e.target.value) : null);
              setActiveConv(null);
              setPage(1);
            }}
          >
            {stores.length === 0 ? (
              <option value="">Chưa có cửa hàng</option>
            ) : (
              stores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="conversations-layout">
        <div className="card conv-list-panel">
          <div className="toolbar" style={{ flexDirection: "column", alignItems: "stretch" }}>
            <input
              type="search"
              className="input"
              placeholder="Tìm theo tiêu đề hội thoại..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            <select
              className="select"
              value={channel}
              onChange={(e) => {
                setChannel(e.target.value as Channel | "");
                setPage(1);
              }}
            >
              <option value="">Tất cả kênh</option>
              <option value="WEB">WEB</option>
              <option value="ZALO">ZALO</option>
            </select>
          </div>

          <div className="conv-list-scroll">
            {loading ? (
              <div className="loading-state">Đang tải danh sách...</div>
            ) : items.length === 0 ? (
              <div className="empty-state">Cửa hàng chưa có lịch sử hội thoại.</div>
            ) : (
              items.map((conv) => (
                <div
                  key={conv.id}
                  className={`conv-item${activeConv?.id === conv.id ? " active" : ""}`}
                  onClick={() => void openConversation(conv.id)}
                >
                  <div className="conv-item-title">{conv.title}</div>
                  {conv.last_message_preview && (
                    <div className="conv-item-preview">{conv.last_message_preview}</div>
                  )}
                  <div className="conv-item-meta">
                    <span className="badge badge-info">{conv.channel}</span>
                    <span>
                      {conv.message_count} tin • {formatDateTime(conv.updated_at)}
                    </span>
                  </div>
                </div>
              ))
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

        <div className="card conv-detail-panel">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                {activeConv ? activeConv.title : "Chi tiết cuộc hội thoại"}
              </h2>
              {activeConv && (
                <div className="cell-sub">
                  Kênh {activeConv.channel} • Tạo lúc {formatDateTime(activeConv.created_at)}
                </div>
              )}
            </div>
            {activeConv && (
              <button
                type="button"
                className="btn btn-danger-outline btn-sm"
                onClick={() => {
                  const found = items.find((i) => i.id === activeConv.id);
                  if (found) setDeleteTarget(found);
                }}
              >
                Xóa hội thoại
              </button>
            )}
          </div>

          <div className="chat-messages">
            {detailLoading ? (
              <div className="loading-state">Đang tải tin nhắn...</div>
            ) : !activeConv ? (
              <div className="chat-empty">
                Chọn một cuộc hội thoại ở danh sách bên trái để xem nội dung và nguồn tham khảo.
              </div>
            ) : activeConv.messages.length === 0 ? (
              <div className="empty-state">Cuộc hội thoại chưa có tin nhắn nào.</div>
            ) : (
              activeConv.messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`bubble-row ${msg.role === "USER" ? "user" : "assistant"}${
                    msg.response_status === "NO_DATA" ? " no-data" : ""
                  }`}
                  style={{ maxWidth: "88%" }}
                >
                  <div className="bubble">{msg.content}</div>
                  <div className="bubble-meta">
                    <span>{msg.role === "USER" ? "Khách hàng" : "Trợ lý"}</span>
                    <span>•</span>
                    <span>{formatDateTime(msg.created_at)}</span>
                    {msg.response_status && <ResponseStatusBadge status={msg.response_status} />}
                  </div>
                  {msg.role === "ASSISTANT" && msg.sources.length > 0 && (
                    <div style={{ marginTop: 8, width: "100%", maxWidth: 520 }}>
                      <SourceList sources={msg.sources} />
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Xác nhận xóa hội thoại"
        message={`Xóa cuộc hội thoại "${deleteTarget?.title ?? ""}" sẽ xóa toàn bộ tin nhắn và nguồn tham khảo bên trong.`}
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
