import { useEffect, useState } from "react";
import { ApiError } from "../api/client";
import { getDashboardSummaryApi, listStoresApi } from "../api/endpoints";
import { BookIcon, FileIcon, HistoryIcon, StoreIcon } from "../components/Icons";
import { SevenDayChart } from "../components/SevenDayChart";
import type { DashboardSummary, Store } from "../types";

export function DashboardPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [selectedStoreId, setSelectedStoreId] = useState<string>("");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listStoresApi({ page: 1, page_size: 100 })
      .then((res) => setStores(res.items))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const storeId = selectedStoreId ? Number(selectedStoreId) : null;
    getDashboardSummaryApi(storeId)
      .then((data) => setSummary(data))
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Không thể tải dữ liệu tổng quan.");
      })
      .finally(() => setLoading(false));
  }, [selectedStoreId]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Tổng quan hệ thống</h1>
          <p className="page-subtitle">
            Theo dõi kho tri thức, trạng thái dịch vụ và hoạt động hội thoại 7 ngày gần nhất
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select select-inline"
            aria-label="Lọc theo cửa hàng"
            value={selectedStoreId}
            onChange={(e) => setSelectedStoreId(e.target.value)}
          >
            <option value="">Tất cả cửa hàng</option>
            {stores.map((s) => (
              <option key={s.id} value={String(s.id)}>
                {s.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {loading && !summary ? (
        <div className="card loading-state">Đang tải số liệu tổng quan...</div>
      ) : summary ? (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div>
                <div className="kpi-label">Cửa hàng</div>
                <div className="kpi-value">{summary.total_stores}</div>
                <div className="kpi-meta">{summary.active_stores} đang hoạt động</div>
              </div>
              <div className="kpi-icon">
                <StoreIcon size={20} />
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">Tài liệu</div>
                <div className="kpi-value">{summary.total_documents}</div>
                <div className="kpi-meta">{summary.total_chunks} đoạn kiến thức</div>
              </div>
              <div className="kpi-icon">
                <FileIcon size={20} />
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">Kiến thức thủ công</div>
                <div className="kpi-value">
                  {summary.total_faqs + summary.total_products + summary.total_policies}
                </div>
                <div className="kpi-meta">
                  {summary.total_products} SP • {summary.total_faqs} FAQ • {summary.total_policies} CS
                </div>
              </div>
              <div className="kpi-icon">
                <BookIcon size={20} />
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">Hội thoại</div>
                <div className="kpi-value">{summary.total_conversations}</div>
                <div className="kpi-meta">{summary.total_messages} tin nhắn</div>
              </div>
              <div className="kpi-icon">
                <HistoryIcon size={20} />
              </div>
            </div>
          </div>

          <div className="dashboard-grid">
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Hoạt động hội thoại 7 ngày gần nhất</h2>
                <span className="badge badge-info">UTC</span>
              </div>
              <div className="card-body">
                <SevenDayChart data={summary.seven_day_activity} />
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Trạng thái hệ thống</h2>
              </div>
              <div className="card-body">
                <div className="status-list">
                  <div className="status-row">
                    <span className="status-label">Cơ sở dữ liệu SQLite</span>
                    <span className="badge badge-success">
                      {summary.system_status.database === "ok" ? "Ổn định" : "Lỗi"}
                    </span>
                  </div>
                  <div className="status-row">
                    <span className="status-label">Gemini API</span>
                    {summary.system_status.gemini_configured ? (
                      <span className="badge badge-success">Đã cấu hình</span>
                    ) : (
                      <span className="badge badge-warning">Chưa có khóa</span>
                    )}
                  </div>
                  <div className="status-row">
                    <span className="status-label">Model AI</span>
                    <span className="badge badge-info">{summary.system_status.gemini_model}</span>
                  </div>
                </div>

                <h3
                  className="info-section-title"
                  style={{ marginTop: 20 }}
                >
                  Trạng thái xử lý tài liệu
                </h3>
                <div className="doc-breakdown">
                  <div className="breakdown-box">
                    <div className="breakdown-value" style={{ color: "var(--success-text)" }}>
                      {summary.completed_documents}
                    </div>
                    <div className="breakdown-label">Hoàn tất</div>
                  </div>
                  <div className="breakdown-box">
                    <div className="breakdown-value" style={{ color: "var(--info-text)" }}>
                      {summary.processing_documents}
                    </div>
                    <div className="breakdown-label">Đang xử lý</div>
                  </div>
                  <div className="breakdown-box">
                    <div className="breakdown-value" style={{ color: "var(--danger-text)" }}>
                      {summary.failed_documents}
                    </div>
                    <div className="breakdown-label">Lỗi</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
