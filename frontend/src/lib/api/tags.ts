/**
 * Tags API client for fetching topic/region/policy area tags.
 */

import { apiClient } from './client';
import type { TagResponse, PaginatedResponse } from '@/types/api';

/**
 * Get all tags with optional category filter.
 */
export async function getTags(params?: {
  category?: 'region' | 'topic' | 'policy_area';
}): Promise<PaginatedResponse<TagResponse>> {
  const urlParams = new URLSearchParams();
  if (params?.category) urlParams.set('category', params.category);

  const queryString = urlParams.toString();
  const url = `/tags${queryString ? `?${queryString}` : ''}`;

  const response = await apiClient.get<TagResponse[]>(url);
  return { success: true, data: response.data, meta: { page: 1, per_page: response.data.length, total: response.data.length, total_pages: 1 } };
}
