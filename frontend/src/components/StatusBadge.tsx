import type { DocumentStatus, RecordStatus, ResponseStatus, StoreStatus } from "../types";

export function ActiveStatusBadge({ status }: { status: StoreStatus | RecordStatus }) {
  if (status === "ACTIVE") {
    return <span className="badge badge-success">Hoạt động</span>;
  }
  return <span className="badge badge-neutral">Tạm ngưng</span>;
}

export function DocumentStatusBadge({ status }: { status: DocumentStatus }) {
  switch (status) {
    case "COMPLETED":
      return <span className="badge badge-success">Hoàn tất</span>;
    case "PROCESSING":
      return (
        <span className="badge badge-info">
          <span className="spinner" style={{ width: 10, height: 10, borderWidth: 1.5 }} />
          Đang xử lý
        </span>
      );
    case "FAILED":
      return <span className="badge badge-danger">Lỗi</span>;
  }
}

export function ResponseStatusBadge({ status }: { status: ResponseStatus }) {
  switch (status) {
    case "SUCCESS":
      return <span className="badge badge-success">Thành công</span>;
    case "NO_DATA":
      return <span className="badge badge-warning">Chưa có thông tin</span>;
    case "ERROR":
      return <span className="badge badge-danger">Lỗi</span>;
  }
}
