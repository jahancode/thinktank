/**
 * Admin API client for dashboard stats, user management, and crawler control.
 */

import { apiClient } from './client';

export interface DashboardStats {
  users: {
    total: number;
    active_today: number;
    pro_subscribers: number;
  };
  reports: {
    total: number;
    translated: number;
    pending: number;
    processing: number;
    failed: number;
  };
  ai_cost_this_month: number;
  active_sources: number;
}

export interface CrawlerSource {
  id: string;
  name: string;
  slug: string;
  base_url: string;
  category: string | null;
  is_active: boolean;
  has_parser: boolean;
  last_crawled_at: string | null;
  last_success_at: string | null;
  consecutive_failures: number;
  report_count: number;
  full_count: number;
  summary_count: number;
  translated_count: number;
  pending_count: number;
  failed_count: number;
  avg_word_count: number;
}

export interface AiCosts {
  period: string;
  total_cost_usd: number;
  total_translations: number;
  by_model: Record<string, { cost: number; translations: number }>;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string | null;
  role: string;
  tier: string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
  reports_viewed: number;
  pdfs_downloaded: number;
}

/**
 * Get admin dashboard stats.
 */
export async function getDashboardStats(): Promise<DashboardStats> {
  const response = await apiClient.get<{ success: boolean; data: DashboardStats }>(
    '/admin/stats'
  );
  return response.data.data;
}

/**
 * Get crawler/source status.
 */
export async function getCrawlerStatus(): Promise<CrawlerSource[]> {
  const response = await apiClient.get<{ success: boolean; data: CrawlerSource[] }>(
    '/admin/crawler/status'
  );
  return response.data.data;
}

/**
 * Trigger a crawler for a specific source.
 */
export async function triggerCrawler(
  sourceId: string
): Promise<{ success: boolean; message: string; task_id?: string }> {
  const response = await apiClient.post<{
    success: boolean;
    message: string;
    task_id?: string;
  }>(`/admin/crawler/${sourceId}/run`);
  return response.data;
}

/**
 * Get Celery task status.
 */
export interface TaskStatus {
  task_id: string;
  state: 'PENDING' | 'STARTED' | 'SUCCESS' | 'FAILURE' | 'RETRY';
  result?: {
    status?: string;
    source?: string;
    total_found?: number;
    saved?: number;
    skipped?: number;
    error?: string;
    [key: string]: unknown;
  };
  error?: string;
}

export async function getTaskStatus(taskId: string): Promise<TaskStatus> {
  const response = await apiClient.get<TaskStatus>(
    `/admin/crawler/task/${taskId}`
  );
  return response.data;
}

/**
 * Get AI translation costs.
 */
export async function getAiCosts(
  period: 'day' | 'week' | 'month' | 'year' = 'month'
): Promise<AiCosts> {
  const response = await apiClient.get<{ success: boolean; data: AiCosts }>(
    `/admin/costs?period=${period}`
  );
  return response.data.data;
}

// ---------------------------------------------------------------------------
// Translation model management
// ---------------------------------------------------------------------------

export interface AdminTranslationModel {
  id: string;
  model_id: string;
  display_name: string;
  provider: string;
  pricing_prompt: number;
  pricing_completion: number;
  context_length: number | null;
  is_enabled: boolean;
  is_free: boolean;
  sort_order: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface OpenRouterModel {
  id: string;
  name: string;
  provider: string;
  pricing_prompt: number;
  pricing_completion: number;
  context_length: number | null;
  is_free: boolean;
}

/**
 * List all admin-managed translation models.
 */
export async function getAdminModels(): Promise<AdminTranslationModel[]> {
  const response = await apiClient.get<{ success: boolean; data: AdminTranslationModel[] }>(
    '/admin/models'
  );
  return response.data.data;
}

/**
 * Browse OpenRouter model catalog.
 */
export async function browseOpenRouterModels(search?: string): Promise<OpenRouterModel[]> {
  const params = search ? `?search=${encodeURIComponent(search)}` : '';
  const response = await apiClient.get<{ success: boolean; data: OpenRouterModel[] }>(
    `/admin/models/openrouter${params}`
  );
  return response.data.data;
}

/**
 * Add a translation model.
 */
export async function addModel(body: {
  model_id: string;
  display_name?: string;
  pricing_prompt?: number;
  pricing_completion?: number;
  context_length?: number | null;
  is_free?: boolean;
}): Promise<{ success: boolean; message: string; data?: { id: string; model_id: string } }> {
  const response = await apiClient.post<{
    success: boolean;
    message: string;
    data?: { id: string; model_id: string };
  }>('/admin/models', body);
  return response.data;
}

/**
 * Update a translation model.
 */
export async function updateModel(
  id: string,
  body: {
    display_name?: string;
    is_enabled?: boolean;
    is_free?: boolean;
    pricing_prompt?: number;
    pricing_completion?: number;
    sort_order?: number;
  }
): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.patch<{ success: boolean; message: string }>(
    `/admin/models/${id}`,
    body
  );
  return response.data;
}

/**
 * Delete a translation model.
 */
export async function deleteModel(id: string): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.delete<{ success: boolean; message: string }>(
    `/admin/models/${id}`
  );
  return response.data;
}

// ---------------------------------------------------------------------------
// Translation management
// ---------------------------------------------------------------------------

export interface TranslationReport {
  id: string;
  title_en: string | null;
  title_fa: string | null;
  status: string;
  source_name: string | null;
  source_id: string | null;
  word_count: number | null;
  translation_model: string | null;
  translation_cost: number | null;
  processing_error: string | null;
  retry_count: number;
  published_at: string | null;
  created_at: string | null;
}

export interface TranslationStats {
  total: number;
  pending: number;
  processing: number;
  translated: number;
  failed: number;
}

/**
 * List reports for translation management.
 */
export async function getTranslations(params?: {
  status?: string;
  source_id?: string;
  page?: number;
  per_page?: number;
}): Promise<{
  data: TranslationReport[];
  meta: { page: number; per_page: number; total: number; total_pages: number };
}> {
  const urlParams = new URLSearchParams();
  if (params?.status) urlParams.set('status', params.status);
  if (params?.source_id) urlParams.set('source_id', params.source_id);
  if (params?.page) urlParams.set('page', String(params.page));
  if (params?.per_page) urlParams.set('per_page', String(params.per_page));

  const qs = urlParams.toString();
  const response = await apiClient.get<{
    success: boolean;
    data: TranslationReport[];
    meta: { page: number; per_page: number; total: number; total_pages: number };
  }>(`/admin/translations${qs ? `?${qs}` : ''}`);
  return response.data;
}

/**
 * Get translation queue stats.
 */
export async function getTranslationStats(): Promise<TranslationStats> {
  const response = await apiClient.get<{
    success: boolean;
    data: TranslationStats;
  }>('/admin/translations/stats');
  return response.data.data;
}

/**
 * Translate a single report.
 */
export async function translateReport(
  reportId: string,
  model?: string
): Promise<{ success: boolean; message: string; model?: string; cost_usd?: number }> {
  const params = model ? `?model=${encodeURIComponent(model)}` : '';
  const response = await apiClient.post<{
    success: boolean;
    message: string;
    model?: string;
    cost_usd?: number;
  }>(`/admin/translations/${reportId}/translate${params}`);
  return response.data;
}

/**
 * Translate a batch of pending reports.
 */
export async function translateBatch(body: {
  source_id?: string;
  model?: string;
  limit?: number;
}): Promise<{ success: boolean; message: string; queued: number }> {
  const response = await apiClient.post<{
    success: boolean;
    message: string;
    queued: number;
  }>('/admin/translations/translate-batch', body);
  return response.data;
}

/**
 * List admin users.
 */
export async function getAdminUsers(params?: {
  page?: number;
  per_page?: number;
  tier?: string;
  role?: string;
}): Promise<{ data: AdminUser[]; meta: { page: number; per_page: number; total: number; total_pages: number } }> {
  const urlParams = new URLSearchParams();
  if (params?.page) urlParams.set('page', String(params.page));
  if (params?.per_page) urlParams.set('per_page', String(params.per_page));
  if (params?.tier) urlParams.set('tier', params.tier);
  if (params?.role) urlParams.set('role', params.role);

  const queryString = urlParams.toString();
  const response = await apiClient.get<{
    success: boolean;
    data: AdminUser[];
    meta: { page: number; per_page: number; total: number; total_pages: number };
  }>(`/admin/users${queryString ? `?${queryString}` : ''}`);
  return response.data;
}
