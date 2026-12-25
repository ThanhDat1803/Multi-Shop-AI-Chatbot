import type { MessageSource } from "../types";
import { formatVnd, sourceTypeBadgeClass, sourceTypeLabel } from "../utils/format";

export function SourceList({ sources }: { sources: MessageSource[] }) {
  if (sources.length === 0) {
    return (
      <p style={{ fontSize: 13, color: "var(--text-light)", margin: 0 }}>
        Không có nguồn tham khảo được sử dụng cho phản hồi này.
      </p>
    );
  }

  return (
    <div>
      {sources.map((src, index) => (
        <div key={`${src.source_type}-${src.source_id ?? "deleted"}-${index}`} className="source-card">
          <div className="source-card-header">
            <span className={`badge ${sourceTypeBadgeClass(src.source_type)}`}>
              {sourceTypeLabel(src.source_type)}
            </span>
            {src.page_number !== null && src.page_number !== undefined && (
              <span style={{ fontSize: 11, color: "var(--text-light)" }}>
                Trang {src.page_number}
              </span>
            )}
            {src.sheet_name && (
              <span style={{ fontSize: 11, color: "var(--text-light)" }}>
                Sheet: {src.sheet_name}
              </span>
            )}
          </div>
          <div className="source-title">{src.title}</div>
          {src.snippet && <p className="source-snippet">{src.snippet}</p>}
          {src.source_type === "PRODUCT" && src.price !== null && src.price !== undefined && (
            <div className="source-meta">
              {formatVnd(src.price)} •{" "}
              {(src.stock_quantity ?? 0) > 0
                ? `Còn ${src.stock_quantity} sản phẩm`
                : "Hết hàng"}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
