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
