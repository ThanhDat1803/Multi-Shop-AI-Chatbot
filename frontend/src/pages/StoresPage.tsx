import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createStoreApi,
  deleteStoreApi,
  listStoresApi,
  updateStoreApi,
} from "../api/endpoints";
import { ConfirmModal } from "../components/ConfirmModal";
import { Pagination } from "../components/Pagination";
import { ActiveStatusBadge } from "../components/StatusBadge";
import type { Store, StorePayload, StoreStatus } from "../types";
import { formatDateTime } from "../utils/format";

const PAGE_SIZE = 10;

const emptyForm: StorePayload = {
  name: "",
  description: "",
  address: "",
  opening_hours: "",
  phone: "",
  status: "ACTIVE",
};

export function StoresPage() {
  const [items, setItems] = useState<Store[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StoreStatus | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Store | null>(null);
  const [form, setForm] = useState<StorePayload>(emptyForm);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<Store | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadStores = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listStoresApi({
        page,
        page_size: PAGE_SIZE,
        search: search.trim() || undefined,
        status: statusFilter,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể tải danh sách cửa hàng.");
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter]);

  useEffect(() => {
    void loadStores();
  }, [loadStores]);

  function openCreateModal() {
    setEditing(null);
    setForm(emptyForm);
    setFormError(null);
    setModalOpen(true);
  }

  function openEditModal(store: Store) {
    setEditing(store);
    setForm({
      name: store.name,
      description: store.description,
      address: store.address,
      opening_hours: store.opening_hours,
      phone: store.phone,
      status: store.status,
    });
    setFormError(null);
    setModalOpen(true);
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    if (!form.name.trim()) {
      setFormError("Tên cửa hàng không được để trống.");
      return;
    }
    setFormError(null);
    setSaving(true);
    try {
      if (editing) {
        await updateStoreApi(editing.id, form);
      } else {
        await createStoreApi(form);
      }
      setModalOpen(false);
      await loadStores();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Không thể lưu cửa hàng.");
    } finally {
      setSaving(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await deleteStoreApi(deleteTarget.id);
      setDeleteTarget(null);
      if (items.length === 1 && page > 1) {
        setPage(page - 1);
      } else {
        await loadStores();
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể xóa cửa hàng.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Quản lý cửa hàng</h1>
          <p className="page-subtitle">
            Mỗi cửa hàng sở hữu kho tri thức, sản phẩm và lịch sử hội thoại hoàn toàn tách biệt
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreateModal}>
          + Thêm cửa hàng
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        <div className="toolbar">
          <div className="toolbar-group">
            <input
              type="search"
              className="input search-input"
              placeholder="Tìm theo tên cửa hàng..."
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
                setStatusFilter(e.target.value as StoreStatus | "");
                setPage(1);
              }}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="ACTIVE">Hoạt động</option>
              <option value="INACTIVE">Tạm ngưng</option>
            </select>
          </div>
          <div style={{ fontSize: 13, color: "var(--text-light)" }}>
            Tổng: <strong>{total}</strong> cửa hàng
          </div>
        </div>

        <div className="table-wrap">
          {loading ? (
            <div className="loading-state">Đang tải danh sách cửa hàng...</div>
          ) : items.length === 0 ? (
            <div className="empty-state">Chưa có cửa hàng nào phù hợp.</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Tên cửa hàng</th>
                  <th>Địa chỉ & Giờ mở cửa</th>
                  <th>Số điện thoại</th>
                  <th>Trạng thái</th>
                  <th>Cập nhật</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {items.map((store) => (
                  <tr key={store.id}>
                    <td>
                      <div className="cell-primary">{store.name}</div>
                      {store.description && (
                        <div className="cell-sub cell-truncate">{store.description}</div>
                      )}
                    </td>
                    <td>
                      <div>{store.address || "—"}</div>
                      <div className="cell-sub">{store.opening_hours || "Chưa cập nhật giờ"}</div>
                    </td>
                    <td>{store.phone || "—"}</td>
                    <td>
                      <ActiveStatusBadge status={store.status} />
                    </td>
                    <td style={{ whiteSpace: "nowrap", fontSize: 12, color: "var(--text-light)" }}>
                      {formatDateTime(store.updated_at)}
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-soft btn-sm"
                          onClick={() => openEditModal(store)}
                        >
                          Sửa
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger-outline btn-sm"
                          onClick={() => setDeleteTarget(store)}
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

      {modalOpen && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal">
            <div className="modal-header">
              <h3 className="modal-title">
                {editing ? "Chỉnh sửa cửa hàng" : "Thêm cửa hàng mới"}
              </h3>
              <button
                type="button"
                className="modal-close"
                onClick={() => setModalOpen(false)}
                aria-label="Đóng"
              >
                ×
              </button>
            </div>
            <form onSubmit={handleSave}>
              <div className="modal-body">
                {formError && <div className="alert alert-error">{formError}</div>}

                <div className="form-group">
                  <label className="form-label">
                    Tên cửa hàng<span className="required">*</span>
                  </label>
                  <input
                    className="input"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    placeholder="Ví dụ: TechZone Quận 1"
                    required
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Mô tả</label>
                  <textarea
                    className="textarea"
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    placeholder="Mô tả ngắn về ngành hàng, sản phẩm chính..."
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Địa chỉ</label>
                  <input
                    className="input"
                    value={form.address}
                    onChange={(e) => setForm({ ...form, address: e.target.value })}
                    placeholder="123 Lê Lợi, Quận 1, TP.HCM"
                  />
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label">Giờ mở cửa</label>
                    <input
                      className="input"
                      value={form.opening_hours}
                      onChange={(e) => setForm({ ...form, opening_hours: e.target.value })}
                      placeholder="08:00 - 21:00"
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Số điện thoại</label>
                    <input
                      className="input"
                      value={form.phone}
                      onChange={(e) => setForm({ ...form, phone: e.target.value })}
                      placeholder="0901234567"
                    />
                  </div>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Trạng thái</label>
                  <select
                    className="select"
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value as StoreStatus })}
                  >
                    <option value="ACTIVE">Hoạt động</option>
                    <option value="INACTIVE">Tạm ngưng</option>
                  </select>
                </div>
              </div>

              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setModalOpen(false)}
                  disabled={saving}
                >
                  Hủy
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Đang lưu..." : editing ? "Lưu thay đổi" : "Tạo cửa hàng"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Xác nhận xóa cửa hàng"
        message={`Bạn có chắc muốn xóa mềm cửa hàng "${deleteTarget?.name ?? ""}"? Cửa hàng sẽ bị ẩn khỏi hệ thống nhưng dữ liệu vẫn được bảo toàn.`}
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
