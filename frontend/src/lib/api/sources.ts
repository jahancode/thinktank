/**
 * Sources API client for fetching think tank sources.
 */

import { apiClient } from './client';
import type {
  SourceResponse,
  PaginatedResponse,
  SingleResponse,
} from '@/types/api';

/**
 * Get all sources with optional filtering.
 */
export async function getSources(params?: {
  category?: string;
  is_active?: boolean;
}): Promise<PaginatedResponse<SourceResponse>> {
  const urlParams = new URLSearchParams();

  if (params?.category) urlParams.set('category', params.category);
  if (params?.is_active !== undefined) urlParams.set('is_active', String(params.is_active));

  const queryString = urlParams.toString();
  const url = `/sources${queryString ? `?${queryString}` : ''}`;

  const response = await apiClient.get<PaginatedResponse<SourceResponse>>(url);
  return response.data;
}

/**
 * Get a single source by ID or slug.
 */
export async function getSource(slugOrId: string): Promise<SourceResponse> {
  const response = await apiClient.get<SingleResponse<SourceResponse>>(
    `/sources/${slugOrId}`
  );
  return response.data.data;
}

/**
 * Get reports from a specific source.
 */
export async function getSourceReports(
  sourceId: string,
  page: number = 1,
  perPage: number = 20
): Promise<PaginatedResponse<any>> {
  const response = await apiClient.get<PaginatedResponse<any>>(
    `/reports?source_id=${sourceId}&page=${page}&per_page=${perPage}`
  );
  return response.data;
}
