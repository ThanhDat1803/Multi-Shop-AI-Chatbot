import { apiRequest, buildQuery } from "./client";
import type {
  Admin,
  Channel,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  DashboardSummary,
  DocumentDetail,
  DocumentItem,
  DocumentStatus,
  FAQItem,
  FAQPayload,
  PaginatedResponse,
  PolicyItem,
  PolicyPayload,
  ProductItem,
  ProductPayload,
  RecordStatus,
  Store,
  StorePayload,
  StoreStatus,
  TokenResponse,
} from "../types";

// === Auth ===
export function loginApi(username: string, password: string): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/auth/login", {
    method: "POST",
    body: { username, password },
    skipAuth: true,
  });
}

export function getMeApi(): Promise<Admin> {
  return apiRequest<Admin>("/api/auth/me");
}

// === Dashboard ===
export function getDashboardSummaryApi(storeId?: number | null): Promise<DashboardSummary> {
  const query = buildQuery({ store_id: storeId ?? undefined });
  return apiRequest<DashboardSummary>(`/api/dashboard/summary${query}`);
}

// === Stores ===
export function listStoresApi(params: {
  page?: number;
  page_size?: number;
  search?: string;
  status?: StoreStatus | "";
}): Promise<PaginatedResponse<Store>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<Store>>(`/api/stores${query}`);
}

export function createStoreApi(payload: StorePayload): Promise<Store> {
  return apiRequest<Store>("/api/stores", { method: "POST", body: payload });
}

export function updateStoreApi(storeId: number, payload: Partial<StorePayload>): Promise<Store> {
  return apiRequest<Store>(`/api/stores/${storeId}`, { method: "PATCH", body: payload });
}

export function deleteStoreApi(storeId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}`, { method: "DELETE" });
}

// === Documents ===
export function listDocumentsApi(
  storeId: number,
  params: { page?: number; page_size?: number; search?: string; status?: DocumentStatus | "" }
): Promise<PaginatedResponse<DocumentItem>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<DocumentItem>>(`/api/stores/${storeId}/documents${query}`);
}

export function uploadDocumentApi(storeId: number, file: File): Promise<DocumentItem> {
  const formData = new FormData();
  formData.append("file", file);
  return apiRequest<DocumentItem>(`/api/stores/${storeId}/documents`, {
    method: "POST",
    body: formData,
  });
}

export function getDocumentDetailApi(storeId: number, documentId: number): Promise<DocumentDetail> {
  return apiRequest<DocumentDetail>(`/api/stores/${storeId}/documents/${documentId}`);
}

export function reprocessDocumentApi(storeId: number, documentId: number): Promise<DocumentItem> {
  return apiRequest<DocumentItem>(`/api/stores/${storeId}/documents/${documentId}/reprocess`, {
    method: "POST",
  });
}

export function deleteDocumentApi(storeId: number, documentId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}/documents/${documentId}`, {
    method: "DELETE",
  });
}

// === FAQs ===
export function listFaqsApi(
  storeId: number,
  params: { page?: number; page_size?: number; search?: string; status?: RecordStatus | "" }
): Promise<PaginatedResponse<FAQItem>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<FAQItem>>(`/api/stores/${storeId}/faqs${query}`);
}

export function createFaqApi(storeId: number, payload: FAQPayload): Promise<FAQItem> {
  return apiRequest<FAQItem>(`/api/stores/${storeId}/faqs`, { method: "POST", body: payload });
}

export function updateFaqApi(
  storeId: number,
  faqId: number,
  payload: Partial<FAQPayload>
): Promise<FAQItem> {
  return apiRequest<FAQItem>(`/api/stores/${storeId}/faqs/${faqId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function deleteFaqApi(storeId: number, faqId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}/faqs/${faqId}`, { method: "DELETE" });
}

// === Products ===
export function listProductsApi(
  storeId: number,
  params: {
    page?: number;
    page_size?: number;
    search?: string;
    category?: string;
    status?: RecordStatus | "";
  }
): Promise<PaginatedResponse<ProductItem>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<ProductItem>>(`/api/stores/${storeId}/products${query}`);
}

export function createProductApi(storeId: number, payload: ProductPayload): Promise<ProductItem> {
  return apiRequest<ProductItem>(`/api/stores/${storeId}/products`, {
    method: "POST",
    body: payload,
  });
}

export function updateProductApi(
  storeId: number,
  productId: number,
  payload: Partial<ProductPayload>
): Promise<ProductItem> {
  return apiRequest<ProductItem>(`/api/stores/${storeId}/products/${productId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function deleteProductApi(storeId: number, productId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}/products/${productId}`, {
    method: "DELETE",
  });
}

// === Policies ===
export function listPoliciesApi(
  storeId: number,
  params: { page?: number; page_size?: number; search?: string; status?: RecordStatus | "" }
): Promise<PaginatedResponse<PolicyItem>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<PolicyItem>>(`/api/stores/${storeId}/policies${query}`);
}

export function createPolicyApi(storeId: number, payload: PolicyPayload): Promise<PolicyItem> {
  return apiRequest<PolicyItem>(`/api/stores/${storeId}/policies`, {
    method: "POST",
    body: payload,
  });
}

export function updatePolicyApi(
  storeId: number,
  policyId: number,
  payload: Partial<PolicyPayload>
): Promise<PolicyItem> {
  return apiRequest<PolicyItem>(`/api/stores/${storeId}/policies/${policyId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function deletePolicyApi(storeId: number, policyId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}/policies/${policyId}`, {
    method: "DELETE",
  });
}

// === Chat & Conversations ===
export function sendChatApi(payload: {
  store_id: number;
  message: string;
  conversation_id?: number | null;
  channel?: Channel;
}): Promise<ChatResponse> {
  return apiRequest<ChatResponse>("/api/chat", { method: "POST", body: payload });
}

export function listConversationsApi(
  storeId: number,
  params: { page?: number; page_size?: number; channel?: Channel | ""; search?: string }
): Promise<PaginatedResponse<ConversationSummary>> {
  const query = buildQuery(params);
  return apiRequest<PaginatedResponse<ConversationSummary>>(
    `/api/stores/${storeId}/conversations${query}`
  );
}

export function getConversationDetailApi(
  storeId: number,
  conversationId: number
): Promise<ConversationDetail> {
  return apiRequest<ConversationDetail>(
    `/api/stores/${storeId}/conversations/${conversationId}`
  );
}

export function deleteConversationApi(storeId: number, conversationId: number): Promise<void> {
  return apiRequest<void>(`/api/stores/${storeId}/conversations/${conversationId}`, {
    method: "DELETE",
  });
}
