// API Response Types

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface UserResponse {
  id: string;
  email: string;
  full_name?: string;
  avatar_url?: string;
  role: 'user' | 'admin' | 'super_admin';
  subscription_tier: 'free' | 'pro' | 'enterprise';
  subscription_status: string;
  preferred_language: 'en' | 'fa';
  digest_frequency: 'realtime' | 'daily' | 'weekly' | 'none';
  is_verified: boolean;
  created_at: string;
  reports_viewed_this_month?: number;
  pdfs_downloaded_this_month?: number;
  quota_reset_at?: string;
  notification_preferences?: Record<string, boolean>;
  user_interests?: string[];
}

// Source types
export interface SourceBrief {
  id: string;
  name: string;
  slug: string;
  logo_url?: string;
  category?: string;
  country?: string;
}

export interface SourceResponse extends SourceBrief {
  base_url: string;
  description?: string;
  is_active: boolean;
  last_crawled_at?: string;
  created_at: string;
}

// Tag types
export interface TagBrief {
  id: string;
  name_en: string;
  name_fa?: string;
  slug: string;
  category?: string;
}

export interface TagResponse extends TagBrief {
  parent_id?: string;
  usage_count?: number;
}

// Report types
export interface ReportListItem {
  saved_folder?: string;
  saved_notes?: string;
  id: string;
  source_id: string;
  title_en: string;
  title_fa?: string;
  summary_en?: string;
  summary_fa?: string;
  authors?: string[];
  content_type: 'full' | 'summary' | 'abstract';
  article_type?: string;
  is_paid: boolean;
  published_at?: string;
  status: 'pending' | 'processing' | 'translated' | 'failed' | 'archived';
  word_count?: number;
  read_time_minutes?: number;
  view_count: number;
  save_count: number;
  created_at: string;
  source?: SourceBrief;
  tags?: TagBrief[];
}

export interface ReportResponse extends ReportListItem {
  content_en?: string;
  content_fa?: string;
  original_url?: string;
  share_count: number;
  pdf_path?: string;
  updated_at?: string;
}

// Translation model
export interface TranslationModel {
  id: string;
  name: string;
  free: boolean;
}

// Pagination
export interface PaginationMeta {
  page: number;
  per_page: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  meta: PaginationMeta;
}

export interface SingleResponse<T> {
  success: boolean;
  data: T;
}

// API Error
export interface ApiError {
  detail: string;
  code?: string;
}

// Quota
export interface QuotaUsage {
  tier: string;
  reports_viewed: number;
  reports_limit: number;
  pdfs_downloaded: number;
  pdfs_limit: number;
  api_calls: number;
  api_calls_limit: number;
  quota_reset_at: string;
}

// Search and Filters
export interface ReportFilters {
  source_id?: string;
  tag_slug?: string;
  date_from?: string;
  date_to?: string;
  sort?: string;
  page?: number;
  per_page?: number;
}

export interface SearchParams extends ReportFilters {
  query: string;
}

// Alert types
export interface AlertResponse {
  id: string;
  keyword: string;
  keyword_fa?: string;
  source_ids?: string[];
  tag_ids?: string[];
  notification_channels: ('email' | 'telegram' | 'push' | 'in_app')[];
  is_active: boolean;
  last_triggered_at?: string;
  trigger_count: number;
  created_at: string;
}

// Notification types
export interface NotificationResponse {
  id: string;
  type: 'email' | 'telegram' | 'push' | 'in_app';
  title: string;
  body?: string;
  report_id?: string;
  is_read: boolean;
  sent_at?: string;
  created_at: string;
}
