import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createFaqApi,
  createPolicyApi,
  createProductApi,
  deleteFaqApi,
  deletePolicyApi,
  deleteProductApi,
  listFaqsApi,
  listPoliciesApi,
  listProductsApi,
  updateFaqApi,
  updatePolicyApi,
  updateProductApi,
} from "../api/endpoints";
import { ConfirmModal } from "../components/ConfirmModal";
import { Pagination } from "../components/Pagination";
import { ActiveStatusBadge } from "../components/StatusBadge";
import type {
  FAQItem,
  FAQPayload,
  PolicyItem,
  PolicyPayload,
  ProductItem,
  ProductPayload,
  RecordStatus,
} from "../types";
import { formatVnd } from "../utils/format";

type SubTab = "faq" | "product" | "policy";
const PAGE_SIZE = 10;

const emptyFaq: FAQPayload = { question: "", answer: "", status: "ACTIVE" };
const emptyPolicy: PolicyPayload = { title: "", content: "", status: "ACTIVE" };
const emptyProduct: ProductPayload = {
  name: "",
  sku: "",
  brand: "",
  model: "",
  variant: "",
  category: "",
  description: "",
  price: 0,
  stock_quantity: 0,
  status: "ACTIVE",
};

export function ManualKnowledgeTab({ storeId }: { storeId: number }) {
  const [subTab, setSubTab] = useState<SubTab>("product");
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<RecordStatus | "">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [faqs, setFaqs] = useState<FAQItem[]>([]);
  const [products, setProducts] = useState<ProductItem[]>([]);
  const [policies, setPolicies] = useState<PolicyItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [faqForm, setFaqForm] = useState<FAQPayload>(emptyFaq);
  const [productForm, setProductForm] = useState<ProductPayload>(emptyProduct);
  const [policyForm, setPolicyForm] = useState<PolicyPayload>(emptyPolicy);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<{ id: number; label: string } | null>(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    setPage(1);
  }, [storeId, subTab]);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    const params = {
      page,
      page_size: PAGE_SIZE,
      search: search.trim() || undefined,
      status: statusFilter,
    };
    try {
      if (subTab === "faq") {
        const res = await listFaqsApi(storeId, params);
        setFaqs(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } else if (subTab === "product") {
        const res = await listProductsApi(storeId, params);
        setProducts(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } else {
        const res = await listPoliciesApi(storeId, params);
        setPolicies(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể tải dữ liệu.");
    } finally {
      setLoading(false);
    }
  }, [storeId, subTab, page, search, statusFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  function openCreate() {
    setEditingId(null);
    setFormError(null);
    setFaqForm(emptyFaq);
    setProductForm(emptyProduct);
    setPolicyForm(emptyPolicy);
    setModalOpen(true);
  }

  function openEditFaq(item: FAQItem) {
    setEditingId(item.id);
    setFormError(null);
    setFaqForm({ question: item.question, answer: item.answer, status: item.status });
    setModalOpen(true);
  }

  function openEditProduct(item: ProductItem) {
    setEditingId(item.id);
    setFormError(null);
    setProductForm({
      name: item.name,
      sku: item.sku,
      brand: item.brand,
      model: item.model,
      variant: item.variant,
      category: item.category,
      description: item.description,
      price: item.price,
      stock_quantity: item.stock_quantity,
      status: item.status,
    });
    setModalOpen(true);
  }

  function openEditPolicy(item: PolicyItem) {
    setEditingId(item.id);
    setFormError(null);
    setPolicyForm({ title: item.title, content: item.content, status: item.status });
    setModalOpen(true);
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    setSaving(true);
    try {
      if (subTab === "faq") {
        if (!faqForm.question.trim() || !faqForm.answer.trim()) {
          setFormError("Vui lòng nhập đầy đủ câu hỏi và câu trả lời.");
          return;
        }
        if (editingId) {
          await updateFaqApi(storeId, editingId, faqForm);
        } else {
          await createFaqApi(storeId, faqForm);
        }
      } else if (subTab === "product") {
        if (!productForm.name.trim()) {
          setFormError("Tên sản phẩm không được để trống.");
          return;
        }
        if (productForm.price < 0 || productForm.stock_quantity < 0) {
          setFormError("Giá bán và tồn kho phải lớn hơn hoặc bằng 0.");
          return;
        }
        if (editingId) {
          await updateProductApi(storeId, editingId, productForm);
        } else {
          await createProductApi(storeId, productForm);
        }
      } else {
        if (!policyForm.title.trim() || !policyForm.content.trim()) {
          setFormError("Vui lòng nhập đầy đủ tiêu đề và nội dung chính sách.");
          return;
        }
        if (editingId) {
          await updatePolicyApi(storeId, editingId, policyForm);
        } else {
          await createPolicyApi(storeId, policyForm);
        }
      }
      setModalOpen(false);
      await loadData();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Không thể lưu bản ghi.");
    } finally {
      setSaving(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      if (subTab === "faq") {
        await deleteFaqApi(storeId, deleteTarget.id);
      } else if (subTab === "product") {
        await deleteProductApi(storeId, deleteTarget.id);
      } else {
        await deletePolicyApi(storeId, deleteTarget.id);
      }
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể xóa bản ghi.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  const addButtonLabel =
    subTab === "faq" ? "+ Thêm FAQ" : subTab === "product" ? "+ Thêm sản phẩm" : "+ Thêm chính sách";

  return (
    <div>
      {error && <div className="alert alert-error">{error}</div>}

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 14,
          flexWrap: "wrap",
          gap: 12,
        }}
      >
        <div className="subtabs">
          <button
            type="button"
            className={`subtab-btn${subTab === "product" ? " active" : ""}`}
            onClick={() => setSubTab("product")}
          >
            Sản phẩm
          </button>
          <button
            type="button"
            className={`subtab-btn${subTab === "faq" ? " active" : ""}`}
            onClick={() => setSubTab("faq")}
          >
            FAQ
          </button>
          <button
            type="button"
            className={`subtab-btn${subTab === "policy" ? " active" : ""}`}
            onClick={() => setSubTab("policy")}
          >
            Chính sách
          </button>
        </div>

        <button type="button" className="btn btn-primary" onClick={openCreate}>
          {addButtonLabel}
        </button>
      </div>

      <div className="card">
        <div className="toolbar">
          <div className="toolbar-group">
            <input
              type="search"
              className="input search-input"
              placeholder="Tìm kiếm (hỗ trợ không dấu)..."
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
                setStatusFilter(e.target.value as RecordStatus | "");
                setPage(1);
              }}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="ACTIVE">Hoạt động</option>
              <option value="INACTIVE">Tạm ngưng</option>
            </select>
          </div>
          <div style={{ fontSize: 13, color: "var(--text-light)" }}>
            Tổng: <strong>{total}</strong> bản ghi
          </div>
        </div>

        <div className="table-wrap">
          {loading ? (
            <div className="loading-state">Đang tải dữ liệu...</div>
          ) : subTab === "product" ? (
            products.length === 0 ? (
              <div className="empty-state">Cửa hàng chưa có sản phẩm nào.</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Sản phẩm</th>
                    <th>Thương hiệu / Danh mục</th>
                    <th>Giá (VND)</th>
                    <th>Tồn kho</th>
                    <th>Trạng thái</th>
                    <th>Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {products.map((p) => (
                    <tr key={p.id}>
                      <td>
                        <div className="cell-primary">{p.name}</div>
                        <div className="cell-sub">
                          {[p.sku ? `SKU: ${p.sku}` : "", p.variant].filter(Boolean).join(" • ") ||
                            "—"}
                        </div>
                      </td>
                      <td>
                        <div>{p.brand || "—"}</div>
                        <div className="cell-sub">{p.category || "Chưa phân loại"}</div>
                      </td>
                      <td style={{ fontWeight: 600, whiteSpace: "nowrap" }}>{formatVnd(p.price)}</td>
                      <td>
                        {p.stock_quantity > 0 ? (
                          <span className="badge badge-success">Còn {p.stock_quantity}</span>
                        ) : (
                          <span className="badge badge-danger">Hết hàng</span>
                        )}
                      </td>
                      <td>
                        <ActiveStatusBadge status={p.status} />
                      </td>
                      <td>
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn btn-soft btn-sm"
                            onClick={() => openEditProduct(p)}
                          >
                            Sửa
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            onClick={() => setDeleteTarget({ id: p.id, label: p.name })}
                          >
                            Xóa
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )
          ) : subTab === "faq" ? (
            faqs.length === 0 ? (
              <div className="empty-state">Cửa hàng chưa có câu hỏi FAQ nào.</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Câu hỏi</th>
                    <th>Câu trả lời</th>
                    <th>Trạng thái</th>
                    <th>Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {faqs.map((f) => (
                    <tr key={f.id}>
                      <td className="cell-primary">{f.question}</td>
                      <td>
                        <div className="cell-truncate">{f.answer}</div>
                      </td>
                      <td>
                        <ActiveStatusBadge status={f.status} />
                      </td>
                      <td>
                        <div className="table-actions">
                          <button
                            type="button"
                            className="btn btn-soft btn-sm"
                            onClick={() => openEditFaq(f)}
                          >
                            Sửa
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            onClick={() => setDeleteTarget({ id: f.id, label: f.question })}
                          >
                            Xóa
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )
          ) : policies.length === 0 ? (
            <div className="empty-state">Cửa hàng chưa có chính sách nào.</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Tiêu đề chính sách</th>
                  <th>Nội dung</th>
                  <th>Trạng thái</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {policies.map((p) => (
                  <tr key={p.id}>
                    <td className="cell-primary">{p.title}</td>
                    <td>
                      <div className="cell-truncate">{p.content}</div>
                    </td>
                    <td>
                      <ActiveStatusBadge status={p.status} />
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-soft btn-sm"
                          onClick={() => openEditPolicy(p)}
                        >
                          Sửa
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger-outline btn-sm"
                          onClick={() => setDeleteTarget({ id: p.id, label: p.title })}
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
          <div className={`modal${subTab === "product" ? " modal-lg" : ""}`}>
            <div className="modal-header">
              <h3 className="modal-title">
                {editingId ? "Chỉnh sửa" : "Thêm mới"}{" "}
                {subTab === "faq" ? "FAQ" : subTab === "product" ? "sản phẩm" : "chính sách"}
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

                {subTab === "faq" && (
                  <>
                    <div className="form-group">
                      <label className="form-label">
                        Câu hỏi<span className="required">*</span>
                      </label>
                      <input
                        className="input"
                        value={faqForm.question}
                        onChange={(e) => setFaqForm({ ...faqForm, question: e.target.value })}
                        required
                      />
                    </div>
                    <div className="form-group">
                      <label className="form-label">
                        Câu trả lời<span className="required">*</span>
                      </label>
                      <textarea
                        className="textarea"
                        value={faqForm.answer}
                        onChange={(e) => setFaqForm({ ...faqForm, answer: e.target.value })}
                        required
                      />
                    </div>
                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label className="form-label">Trạng thái</label>
                      <select
                        className="select"
                        value={faqForm.status}
                        onChange={(e) =>
                          setFaqForm({ ...faqForm, status: e.target.value as RecordStatus })
                        }
                      >
                        <option value="ACTIVE">Hoạt động</option>
                        <option value="INACTIVE">Tạm ngưng</option>
                      </select>
                    </div>
                  </>
                )}

                {subTab === "policy" && (
                  <>
                    <div className="form-group">
                      <label className="form-label">
                        Tiêu đề<span className="required">*</span>
                      </label>
                      <input
                        className="input"
                        value={policyForm.title}
                        onChange={(e) => setPolicyForm({ ...policyForm, title: e.target.value })}
                        required
                      />
                    </div>
                    <div className="form-group">
                      <label className="form-label">
                        Nội dung chính sách<span className="required">*</span>
                      </label>
                      <textarea
                        className="textarea"
                        style={{ minHeight: 140 }}
                        value={policyForm.content}
                        onChange={(e) => setPolicyForm({ ...policyForm, content: e.target.value })}
                        required
                      />
                    </div>
                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label className="form-label">Trạng thái</label>
                      <select
                        className="select"
                        value={policyForm.status}
                        onChange={(e) =>
                          setPolicyForm({ ...policyForm, status: e.target.value as RecordStatus })
                        }
                      >
                        <option value="ACTIVE">Hoạt động</option>
                        <option value="INACTIVE">Tạm ngưng</option>
                      </select>
                    </div>
                  </>
                )}

                {subTab === "product" && (
                  <>
                    <div className="form-row">
                      <div className="form-group">
                        <label className="form-label">
                          Tên sản phẩm<span className="required">*</span>
                        </label>
                        <input
                          className="input"
                          value={productForm.name}
                          onChange={(e) => setProductForm({ ...productForm, name: e.target.value })}
                          required
                        />
                      </div>
                      <div className="form-group">
                        <label className="form-label">SKU</label>
                        <input
                          className="input"
                          value={productForm.sku}
                          onChange={(e) => setProductForm({ ...productForm, sku: e.target.value })}
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label className="form-label">Thương hiệu</label>
                        <input
                          className="input"
                          value={productForm.brand}
                          onChange={(e) => setProductForm({ ...productForm, brand: e.target.value })}
                        />
                      </div>
                      <div className="form-group">
                        <label className="form-label">Model</label>
                        <input
                          className="input"
                          value={productForm.model}
                          onChange={(e) => setProductForm({ ...productForm, model: e.target.value })}
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label className="form-label">Phiên bản / Biến thể</label>
                        <input
                          className="input"
                          value={productForm.variant}
                          onChange={(e) =>
                            setProductForm({ ...productForm, variant: e.target.value })
                          }
                        />
                      </div>
                      <div className="form-group">
                        <label className="form-label">Danh mục</label>
                        <input
                          className="input"
                          value={productForm.category}
                          onChange={(e) =>
                            setProductForm({ ...productForm, category: e.target.value })
                          }
                        />
                      </div>
                    </div>

                    <div className="form-row">
                      <div className="form-group">
                        <label className="form-label">
                          Giá bán (VND)<span className="required">*</span>
                        </label>
                        <input
                          type="number"
                          min={0}
                          step={1}
                          className="input"
                          value={productForm.price}
                          onChange={(e) =>
                            setProductForm({
                              ...productForm,
                              price: Math.max(0, Math.floor(Number(e.target.value) || 0)),
                            })
                          }
                          required
                        />
                      </div>
                      <div className="form-group">
                        <label className="form-label">Tồn kho</label>
                        <input
                          type="number"
                          min={0}
                          step={1}
                          className="input"
                          value={productForm.stock_quantity}
                          onChange={(e) =>
                            setProductForm({
                              ...productForm,
                              stock_quantity: Math.max(0, Math.floor(Number(e.target.value) || 0)),
                            })
                          }
                        />
                      </div>
                    </div>

                    <div className="form-group">
                      <label className="form-label">Mô tả</label>
                      <textarea
                        className="textarea"
                        value={productForm.description}
                        onChange={(e) =>
                          setProductForm({ ...productForm, description: e.target.value })
                        }
                      />
                    </div>

                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label className="form-label">Trạng thái</label>
                      <select
                        className="select"
                        value={productForm.status}
                        onChange={(e) =>
                          setProductForm({
                            ...productForm,
                            status: e.target.value as RecordStatus,
                          })
                        }
                      >
                        <option value="ACTIVE">Hoạt động</option>
                        <option value="INACTIVE">Tạm ngưng</option>
                      </select>
                    </div>
                  </>
                )}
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
                  {saving ? "Đang lưu..." : "Lưu"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Xác nhận xóa"
        message={`Bạn có chắc muốn xóa "${deleteTarget?.label ?? ""}"?`}
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
