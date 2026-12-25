import { useEffect, useState } from "react";
import { ApiError } from "../api/client";
import { listStoresApi } from "../api/endpoints";
import type { Store } from "../types";
import { DocumentTab } from "./DocumentTab";
import { ManualKnowledgeTab } from "./ManualKnowledgeTab";

export function KnowledgePage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [selectedStoreId, setSelectedStoreId] = useState<number | null>(null);
  const [activeTab, setActiveTab] = useState<"documents" | "manual">("documents");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listStoresApi({ page: 1, page_size: 100 })
      .then((res) => {
        setStores(res.items);
        if (res.items.length > 0) {
          setSelectedStoreId(res.items[0].id);
        }
      })
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Không thể tải danh sách cửa hàng.");
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Kho dữ liệu</h1>
          <p className="page-subtitle">
            Tải lên tài liệu hoặc nhập thủ công sản phẩm, FAQ, chính sách cho từng cửa hàng
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select select-inline"
            aria-label="Chọn cửa hàng"
            value={selectedStoreId ?? ""}
            disabled={stores.length === 0}
            onChange={(e) => setSelectedStoreId(e.target.value ? Number(e.target.value) : null)}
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

      {loading ? (
        <div className="card loading-state">Đang tải danh sách cửa hàng...</div>
      ) : !selectedStoreId ? (
        <div className="card empty-state">
          Vui lòng tạo ít nhất một cửa hàng ở mục <strong>Quản lý cửa hàng</strong> trước khi nạp dữ liệu.
        </div>
      ) : (
        <>
          <div className="tabs">
            <button
              type="button"
              className={`tab-btn${activeTab === "documents" ? " active" : ""}`}
              onClick={() => setActiveTab("documents")}
            >
              Tài liệu đã tải lên
            </button>
            <button
              type="button"
              className={`tab-btn${activeTab === "manual" ? " active" : ""}`}
              onClick={() => setActiveTab("manual")}
            >
              Nhập thủ công
            </button>
          </div>

          {activeTab === "documents" ? (
            <DocumentTab storeId={selectedStoreId} />
          ) : (
            <ManualKnowledgeTab storeId={selectedStoreId} />
          )}
        </>
      )}
    </div>
  );
}
