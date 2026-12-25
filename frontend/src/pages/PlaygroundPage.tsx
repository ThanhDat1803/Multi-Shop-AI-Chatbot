import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { listStoresApi, sendChatApi } from "../api/endpoints";
import { SourceList } from "../components/SourceList";
import { ResponseStatusBadge } from "../components/StatusBadge";
import type { MessageSource, ResponseStatus, Store } from "../types";

interface PlaygroundEntry {
  id: string;
  role: "user" | "assistant";
  content: string;
  status?: ResponseStatus;
  usedGemini?: boolean;
  sources?: MessageSource[];
  timestamp: string;
}

const SAMPLE_QUESTIONS = [
  "Cửa hàng có những sản phẩm nào?",
  "Chính sách bảo hành như thế nào?",
  "Có hỗ trợ giao hàng hỏa tốc không?",
];

export function PlaygroundPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [selectedStoreId, setSelectedStoreId] = useState<number | null>(null);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [entries, setEntries] = useState<PlaygroundEntry[]>([]);
  const [selectedAssistantId, setSelectedAssistantId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [lastError, setLastError] = useState<string | null>(null);

  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listStoresApi({ page: 1, page_size: 100 })
      .then((res) => {
        setStores(res.items);
        if (res.items.length > 0) setSelectedStoreId(res.items[0].id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries, sending]);

  function resetConversation() {
    setConversationId(null);
    setEntries([]);
    setSelectedAssistantId(null);
    setLastError(null);
  }

  function handleStoreChange(storeId: number) {
    setSelectedStoreId(storeId);
    resetConversation();
  }

  async function submitMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || !selectedStoreId || sending) return;

    const nowLabel = new Date().toLocaleTimeString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
    });
    const userEntry: PlaygroundEntry = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
      timestamp: nowLabel,
    };

    setEntries((prev) => [...prev, userEntry]);
    setInput("");
    setLastError(null);
    setSending(true);

    try {
      const res = await sendChatApi({
        store_id: selectedStoreId,
        message: trimmed,
        conversation_id: conversationId,
        channel: "WEB",
      });
      setConversationId(res.conversation_id);
      const assistantEntry: PlaygroundEntry = {
        id: `a-${res.assistant_message_id}`,
        role: "assistant",
        content: res.answer,
        status: res.response_status,
        usedGemini: res.used_gemini,
        sources: res.sources,
        timestamp: new Date(res.created_at).toLocaleTimeString("vi-VN", {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      setEntries((prev) => [...prev, assistantEntry]);
      setSelectedAssistantId(assistantEntry.id);
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Không thể nhận phản hồi từ hệ thống lúc này.";
      setLastError(message);
      const errEntry: PlaygroundEntry = {
        id: `e-${Date.now()}`,
        role: "assistant",
        content: message,
        status: "ERROR",
        sources: [],
        timestamp: nowLabel,
      };
      setEntries((prev) => [...prev, errEntry]);
      setSelectedAssistantId(errEntry.id);
    } finally {
      setSending(false);
    }
  }

  function handleFormSubmit(e: FormEvent) {
    e.preventDefault();
    void submitMessage(input);
  }

  const activeInfo =
    entries.find((e) => e.id === selectedAssistantId && e.role === "assistant") ??
    [...entries].reverse().find((e) => e.role === "assistant") ??
    null;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Chatbot Playground</h1>
          <p className="page-subtitle">
            Kiểm thử trả lời theo từng cửa hàng và đối chiếu nguồn tham khảo thực tế
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select select-inline"
            aria-label="Chọn cửa hàng"
            value={selectedStoreId ?? ""}
            disabled={stores.length === 0}
            onChange={(e) => handleStoreChange(Number(e.target.value))}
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
          <button
            type="button"
            className="btn btn-secondary"
            onClick={resetConversation}
            disabled={entries.length === 0 && !conversationId}
          >
            Hội thoại mới
          </button>
        </div>
      </div>

      <div className="playground-layout">
        <div className="card chat-panel">
          <div className="card-header">
            <h2 className="card-title">Khung trò chuyện</h2>
            {conversationId && (
              <span className="badge badge-neutral">Hội thoại #{conversationId}</span>
            )}
          </div>

          <div className="chat-messages">
            {entries.length === 0 && !sending ? (
              <div className="chat-empty">
                <p style={{ fontWeight: 600, color: "var(--text)", marginBottom: 6 }}>
                  Bắt đầu kiểm thử chatbot của cửa hàng
                </p>
                <p style={{ margin: 0, fontSize: 13 }}>
                  Hệ thống chỉ trả lời dựa trên dữ liệu đã nạp của cửa hàng đang chọn. Không có dữ liệu phù hợp sẽ không gọi Gemini.
                </p>
                <div className="sample-chips">
                  {SAMPLE_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      className="chip-btn"
                      disabled={!selectedStoreId}
                      onClick={() => void submitMessage(q)}
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              entries.map((entry) => {
                const statusClass =
                  entry.status === "NO_DATA"
                    ? " no-data"
                    : entry.status === "ERROR"
                    ? " error"
                    : "";
                return (
                  <div
                    key={entry.id}
                    className={`bubble-row ${entry.role}${statusClass}`}
                    onClick={() => {
                      if (entry.role === "assistant") setSelectedAssistantId(entry.id);
                    }}
                    style={{
                      cursor: entry.role === "assistant" ? "pointer" : "default",
                    }}
                  >
                    <div className="bubble">{entry.content}</div>
                    <div className="bubble-meta">
                      <span>{entry.timestamp}</span>
                      {entry.role === "assistant" && entry.status && (
                        <ResponseStatusBadge status={entry.status} />
                      )}
                      {entry.role === "assistant" && entry.sources && entry.sources.length > 0 && (
                        <span>{entry.sources.length} nguồn</span>
                      )}
                    </div>
                  </div>
                );
              })
            )}

            {sending && (
              <div className="bubble-row assistant">
                <div className="bubble" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span className="spinner" style={{ color: "var(--primary)" }} />
                  <span>Đang truy xuất dữ liệu và tạo phản hồi...</span>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form className="chat-composer" onSubmit={handleFormSubmit}>
            <input
              className="input"
              placeholder={
                selectedStoreId
                  ? "Nhập câu hỏi của khách hàng..."
                  : "Vui lòng tạo cửa hàng trước khi trò chuyện"
              }
              value={input}
              disabled={!selectedStoreId || sending}
              onChange={(e) => setInput(e.target.value)}
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={!selectedStoreId || sending || !input.trim()}
            >
              {sending ? "Đang gửi..." : "Gửi"}
            </button>
          </form>
        </div>

        <aside className="card info-panel">
          <div className="card-header">
            <h2 className="card-title">Thông tin phản hồi</h2>
          </div>
          <div className="info-panel-body">
            {sending ? (
              <div className="alert alert-info" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span className="spinner" />
                Đang xử lý yêu cầu...
              </div>
            ) : !activeInfo ? (
              <div className="empty-state" style={{ padding: "24px 8px" }}>
                Gửi câu hỏi hoặc nhấn vào một tin nhắn trả lời để xem trạng thái và nguồn tham khảo.
              </div>
            ) : (
              <>
                {activeInfo.status === "ERROR" && lastError && (
                  <div className="alert alert-error">
                    <strong>Lỗi xử lý:</strong> Không lưu câu trả lời giả vào lịch sử.
                  </div>
                )}
                {activeInfo.status === "NO_DATA" && (
                  <div className="alert alert-warning">
                    Không tìm thấy nguồn đủ liên quan nên hệ thống <strong>không gọi Gemini</strong>.
                  </div>
                )}

                <div className="info-section">
                  <h3 className="info-section-title">Tổng quan</h3>
                  <div className="status-list">
                    <div className="status-row">
                      <span className="status-label">Trạng thái</span>
                      {activeInfo.status && <ResponseStatusBadge status={activeInfo.status} />}
                    </div>
                    <div className="status-row">
                      <span className="status-label">Xử lý bởi</span>
                      <span className="badge badge-info">
                        {activeInfo.status === "ERROR"
                          ? "Thất bại"
                          : activeInfo.status === "NO_DATA"
                          ? "Mặc định hệ thống"
                          : activeInfo.usedGemini
                          ? "Gemini AI diễn đạt"
                          : "Cơ sở dữ liệu"}
                      </span>
                    </div>
                    <div className="status-row">
                      <span className="status-label">Số nguồn sử dụng</span>
                      <strong>{activeInfo.sources?.length ?? 0}</strong>
                    </div>
                  </div>
                </div>

                <div className="info-section">
                  <h3 className="info-section-title">Nguồn tham khảo</h3>
                  <SourceList sources={activeInfo.sources ?? []} />
                </div>
              </>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
