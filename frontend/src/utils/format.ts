import type { SourceType } from "../types";

export function formatVnd(amount: number): string {
  return `${Math.round(amount).toLocaleString("vi-VN")}đ`;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatShortDate(isoDate: string): string {
  const parts = isoDate.split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}`;
}

export function sourceTypeLabel(sourceType: SourceType): string {
  switch (sourceType) {
    case "PRODUCT":
      return "Sản phẩm";
    case "FAQ":
      return "FAQ";
    case "POLICY":
      return "Chính sách";
    case "CHUNK":
      return "Tài liệu";
  }
}

export function sourceTypeBadgeClass(sourceType: SourceType): string {
  switch (sourceType) {
    case "PRODUCT":
      return "badge-info";
    case "FAQ":
      return "badge-success";
    case "POLICY":
      return "badge-warning";
    case "CHUNK":
      return "badge-neutral";
  }
}
