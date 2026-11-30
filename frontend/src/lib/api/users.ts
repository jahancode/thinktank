/**
 * Users API client for user profile and preferences.
 */

import { apiClient } from './client';
import type { UserResponse, SingleResponse } from '@/types/api';

/**
 * Get current user's profile.
 */
export async function getProfile(): Promise<UserResponse> {
  const response = await apiClient.get<UserResponse>('/users/me');
  return response.data;
}

/**
 * Update current user's profile.
 */
export async function updateProfile(data: {
  full_name?: string;
  preferred_language?: string;
  digest_frequency?: string;
  timezone?: string;
  notification_preferences?: Record<string, boolean>;
}): Promise<UserResponse> {
  const response = await apiClient.patch<UserResponse>(
    '/users/me',
    data
  );
  return response.data;
}
