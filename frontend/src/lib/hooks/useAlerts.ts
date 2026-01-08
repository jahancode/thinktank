/**
 * React Query hooks for alerts data fetching.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  getAlerts,
  createAlert,
  updateAlert,
  deleteAlert,
  toggleAlert,
} from '@/lib/api/alerts';
import type { AlertResponse } from '@/types/api';

/**
 * Hook for fetching all user alerts.
 */
export function useAlerts() {
  return useQuery({
    queryKey: ['alerts'],
    queryFn: getAlerts,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for creating a new alert.
 */
export function useCreateAlert() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: createAlert,
    onSuccess: () => {
      toast.success('هشدار ایجاد شد', { description: 'هشدار جدید با موفقیت ایجاد شد' });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
    onError: () => {
      toast.error('خطا', { description: 'ایجاد هشدار با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for updating an alert.
 */
export function useUpdateAlert() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ alertId, data }: { alertId: string; data: Parameters<typeof updateAlert>[1] }) =>
      updateAlert(alertId, data),
    onSuccess: () => {
      toast.success('هشدار بروزرسانی شد', { description: 'تغییرات با موفقیت ذخیره شد' });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
    onError: () => {
      toast.error('خطا', { description: 'بروزرسانی هشدار با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for deleting an alert.
 */
export function useDeleteAlert() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: deleteAlert,
    onSuccess: () => {
      toast.success('هشدار حذف شد', { description: 'هشدار با موفقیت حذف شد' });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
    onError: () => {
      toast.error('خطا', { description: 'حذف هشدار با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for toggling alert active status.
 */
export function useToggleAlert() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ alertId, isActive }: { alertId: string; isActive: boolean }) =>
      toggleAlert(alertId, isActive),
    onSuccess: (_, variables) => {
      toast.success(
        variables.isActive ? 'هشدار فعال شد' : 'هشدار غیرفعال شد',
        { description: variables.isActive ? 'هشدار اکنون فعال است' : 'هشدار اکنون غیرفعال است' }
      );
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
    onError: () => {
      toast.error('خطا', { description: 'تغییر وضعیت هشدار با مشکل مواجه شد' });
    },
  });
}
