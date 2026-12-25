export type StoreStatus = "ACTIVE" | "INACTIVE";
export type RecordStatus = "ACTIVE" | "INACTIVE";
export type DocumentStatus = "PROCESSING" | "COMPLETED" | "FAILED";
export type Channel = "WEB" | "ZALO";
export type ConversationStatus = "ACTIVE" | "CLOSED";
export type MessageRole = "USER" | "ASSISTANT";
export type ResponseStatus = "SUCCESS" | "NO_DATA" | "ERROR";
export type SourceType = "CHUNK" | "FAQ" | "PRODUCT" | "POLICY";

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Admin {
  id: number;
  username: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  admin: Admin;
}

export interface Store {
  id: number;
  name: string;
  description: string;
  address: string;
  opening_hours: string;
  phone: string;
  status: StoreStatus;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface StorePayload {
  name: string;
  description: string;
  address: string;
  opening_hours: string;
  phone: string;
  status: StoreStatus;
}

export interface DocumentItem {
  id: number;
  store_id: number;
  file_name: string;
  file_type: string;
  size: number;
  status: DocumentStatus;
  error_message: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeChunk {
  id: number;
  store_id: number;
  document_id: number;
  chunk_index: number;
  content: string;
  normalized_content: string;
  page_number: number | null;
  sheet_name: string | null;
  created_at: string;
}

export interface DocumentDetail extends DocumentItem {
  chunks: KnowledgeChunk[];
}

export interface FAQItem {
  id: number;
  store_id: number;
  question: string;
  answer: string;
  status: RecordStatus;
  created_at: string;
  updated_at: string;
}

export interface FAQPayload {
  question: string;
  answer: string;
  status: RecordStatus;
}

export interface ProductItem {
  id: number;
  store_id: number;
  name: string;
  sku: string;
  brand: string;
  model: string;
  variant: string;
  category: string;
  description: string;
  price: number;
  stock_quantity: number;
  status: RecordStatus;
  created_at: string;
  updated_at: string;
}

export interface ProductPayload {
  name: string;
  sku: string;
  brand: string;
  model: string;
  variant: string;
  category: string;
  description: string;
  price: number;
  stock_quantity: number;
  status: RecordStatus;
}

export interface PolicyItem {
  id: number;
  store_id: number;
  title: string;
  content: string;
  status: RecordStatus;
  created_at: string;
  updated_at: string;
}

export interface PolicyPayload {
  title: string;
  content: string;
  status: RecordStatus;
}

export interface MessageSource {
  source_type: SourceType;
  source_id: number | null;
  title: string;
  snippet: string;
  page_number?: number | null;
  sheet_name?: string | null;
  price?: number | null;
  stock_quantity?: number | null;
}

export interface ChatResponse {
  conversation_id: number;
  store_id: number;
  user_message_id: number;
  assistant_message_id: number;
  answer: string;
  response_status: ResponseStatus;
  used_gemini: boolean;
  sources: MessageSource[];
  created_at: string;
}

export interface MessageItem {
  id: number;
  conversation_id: number;
  role: MessageRole;
  content: string;
  response_status: ResponseStatus | null;
  sources: MessageSource[];
  created_at: string;
}

export interface ConversationSummary {
  id: number;
  store_id: number;
  channel: Channel;
  external_user_id: string | null;
  title: string;
  status: ConversationStatus;
  message_count: number;
  last_message_preview: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: number;
  store_id: number;
  channel: Channel;
  external_user_id: string | null;
  title: string;
  status: ConversationStatus;
  created_at: string;
  updated_at: string;
  messages: MessageItem[];
}

export interface DashboardSummary {
  store_id: number | null;
  total_stores: number;
  active_stores: number;
  total_documents: number;
  completed_documents: number;
  processing_documents: number;
  failed_documents: number;
  total_chunks: number;
  total_faqs: number;
  total_products: number;
  total_policies: number;
  total_conversations: number;
  total_messages: number;
  system_status: {
    database: string;
    gemini_configured: boolean;
    gemini_model: string;
  };
  seven_day_activity: Array<{
    date: string;
    conversations: number;
    messages: number;
  }>;
}
