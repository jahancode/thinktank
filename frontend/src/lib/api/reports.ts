/**
 * Reports API client for fetching and managing reports.
 */

import { apiClient } from './client';
import type {
  ReportResponse,
  ReportListItem,
  PaginatedResponse,
  SingleResponse,
  ReportFilters,
  SearchParams,
  TranslationModel,
} from '@/types/api';

/**
 * Get paginated list of reports with optional filtering.
 */
export async function getReports(
  filters: ReportFilters = {}
): Promise<PaginatedResponse<ReportListItem>> {
  const params = new URLSearchParams();

  if (filters.page) params.set('page', String(filters.page));
  if (filters.per_page) params.set('per_page', String(filters.per_page));
  if (filters.source_id) params.set('source_id', filters.source_id);
  if (filters.tag_slug) params.set('tag_slug', filters.tag_slug);
  if (filters.date_from) params.set('date_from', filters.date_from);
  if (filters.date_to) params.set('date_to', filters.date_to);
  if (filters.sort) params.set('sort', filters.sort);

  const queryString = params.toString();
  const url = `/reports${queryString ? `?${queryString}` : ''}`;

  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(url);
  return response.data;
}

/**
 * Get a single report by ID.
 */
export async function getReport(reportId: string): Promise<ReportResponse> {
  const response = await apiClient.get<SingleResponse<ReportResponse>>(
    `/reports/${reportId}`
  );
  return response.data.data;
}

/**
 * Search reports by query string.
 */
export async function searchReports(
  params: SearchParams
): Promise<PaginatedResponse<ReportListItem>> {
  const urlParams = new URLSearchParams();

  urlParams.set('query', params.query);
  if (params.page) urlParams.set('page', String(params.page));
  if (params.per_page) urlParams.set('per_page', String(params.per_page));
  if (params.source_id) urlParams.set('source_id', params.source_id);
  if (params.tag_slug) urlParams.set('tag_slug', params.tag_slug);
  if (params.date_from) urlParams.set('date_from', params.date_from);
  if (params.date_to) urlParams.set('date_to', params.date_to);

  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(
    `/reports/search?${urlParams.toString()}`
  );
  return response.data;
}

/**
 * Get trending reports.
 */
export async function getTrendingReports(
  period: 'day' | 'week' | 'month' = 'week',
  limit: number = 10
): Promise<PaginatedResponse<ReportListItem>> {
  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(
    `/reports/trending?period=${period}&limit=${limit}`
  );
  return response.data;
}

/**
 * Get personalized recommendations for the current user.
 */
export async function getRecommendedReports(
  limit: number = 10
): Promise<PaginatedResponse<ReportListItem>> {
  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(
    `/reports/recommended?limit=${limit}`
  );
  return response.data;
}

/**
 * Save a report to the user's collection.
 */
export async function saveReport(
  reportId: string,
  folder: string = 'default',
  notes?: string
): Promise<{ success: boolean; message: string }> {
  const params = new URLSearchParams();
  params.set('folder', folder);
  if (notes) params.set('notes', notes);

  const response = await apiClient.post<{ success: boolean; message: string }>(
    `/reports/${reportId}/save?${params.toString()}`
  );
  return response.data;
}

/**
 * Remove a report from the user's saved collection.
 */
export async function unsaveReport(
  reportId: string
): Promise<{ message: string }> {
  const response = await apiClient.delete<{ message: string }>(
    `/reports/${reportId}/save`
  );
  return response.data;
}

/**
 * Get PDF download URL for a report.
 */
export async function getReportPdf(
  reportId: string
): Promise<{ success: boolean; data: { pdf_url: string; generated_at?: string } }> {
  const response = await apiClient.get<{
    success: boolean;
    data: { pdf_url: string; generated_at?: string };
  }>(`/reports/${reportId}/pdf`);
  return response.data;
}

/**
 * Fetch full content for a report by re-crawling its detail page.
 */
export async function fetchReportContent(
  reportId: string
): Promise<{ success: boolean; status: string; message: string }> {
  const response = await apiClient.post<{ success: boolean; status: string; message: string }>(
    `/reports/${reportId}/fetch-content`
  );
  return response.data;
}

/**
 * Request translation of a report, optionally with a specific model.
 */
export async function requestTranslation(
  reportId: string,
  model?: string
): Promise<{ success: boolean; status: string; message: string; model?: string }> {
  const response = await apiClient.post<{
    success: boolean;
    status: string;
    message: string;
    model?: string;
  }>(`/reports/${reportId}/translate`, { model });
  return response.data;
}

/**
 * Get available translation models.
 */
export async function getAvailableModels(): Promise<TranslationModel[]> {
  const response = await apiClient.get<{
    success: boolean;
    data: TranslationModel[];
  }>('/reports/available-models');
  return response.data.data;
}

/**
 * Get user's saved reports.
 */
export async function getSavedReports(
  page: number = 1,
  perPage: number = 20
): Promise<PaginatedResponse<ReportListItem>> {
  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(
    `/users/me/saved?page=${page}&per_page=${perPage}`
  );
  return response.data;
}

/**
 * Get user's reading history.
 */
export async function getReadingHistory(
  page: number = 1,
  perPage: number = 20
): Promise<PaginatedResponse<ReportListItem>> {
  const response = await apiClient.get<PaginatedResponse<ReportListItem>>(
    `/users/me/history?page=${page}&per_page=${perPage}`
  );
  return response.data;
}
