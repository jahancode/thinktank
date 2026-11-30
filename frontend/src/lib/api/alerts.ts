/**
 * Alerts API client for managing keyword alerts.
 */

import { apiClient } from './client';
import type { AlertResponse, PaginatedResponse, SingleResponse } from '@/types/api';

/**
 * Get all alerts for the current user.
 */
export async function getAlerts(): Promise<PaginatedResponse<AlertResponse>> {
  const response = await apiClient.get<AlertResponse[]>('/alerts');
  return { success: true, data: response.data, meta: { page: 1, per_page: response.data.length, total: response.data.length, total_pages: 1 } };
}

/**
 * Create a new alert.
 */
export async function createAlert(data: {
  keyword: string;
  keyword_fa?: string;
  source_ids?: string[];
  tag_ids?: string[];
  notification_channels?: ('email' | 'telegram' | 'push' | 'in_app')[];
}): Promise<AlertResponse> {
  const response = await apiClient.post<AlertResponse>('/alerts', data);
  return response.data;
}

/**
 * Update an existing alert.
 */
export async function updateAlert(
  alertId: string,
  data: {
    keyword?: string;
    keyword_fa?: string;
    source_ids?: string[];
    tag_ids?: string[];
    notification_channels?: ('email' | 'telegram' | 'push' | 'in_app')[];
    is_active?: boolean;
  }
): Promise<AlertResponse> {
  const response = await apiClient.patch<AlertResponse>(
    `/alerts/${alertId}`,
    data
  );
  return response.data;
}

/**
 * Delete an alert.
 */
export async function deleteAlert(alertId: string): Promise<{ message: string }> {
  const response = await apiClient.delete<{ message: string }>(`/alerts/${alertId}`);
  return response.data;
}

/**
 * Toggle alert active status.
 */
export async function toggleAlert(
  alertId: string,
  isActive: boolean
): Promise<AlertResponse> {
  return updateAlert(alertId, { is_active: isActive });
}
