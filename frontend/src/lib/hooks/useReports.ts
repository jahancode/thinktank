/**
 * React Query hooks for reports data fetching.
 */

import { useInfiniteQuery, useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  getReports,
  getReport,
  searchReports,
  getTrendingReports,
  getRecommendedReports,
  saveReport,
  unsaveReport,
  getReportPdf,
  getSavedReports,
  fetchReportContent,
  requestTranslation,
  getAvailableModels,
} from '@/lib/api/reports';
import type { ReportFilters, SearchParams, PaginatedResponse, ReportListItem } from '@/types/api';

/**
 * Hook for fetching paginated reports with infinite scroll support.
 */
export function useReports(filters: ReportFilters = {}) {
  return useInfiniteQuery({
    queryKey: ['reports', filters],
    queryFn: ({ pageParam = 1 }) =>
      getReports({ ...filters, page: pageParam }),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => {
      if (lastPage.meta.page < lastPage.meta.total_pages) {
        return lastPage.meta.page + 1;
      }
      return undefined;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook for fetching a single report by ID.
 */
export function useReport(reportId: string | undefined) {
  return useQuery({
    queryKey: ['report', reportId],
    queryFn: () => getReport(reportId!),
    enabled: !!reportId,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}

/**
 * Hook for searching reports.
 */
export function useSearchReports(params: SearchParams | null) {
  return useInfiniteQuery({
    queryKey: ['reports', 'search', params],
    queryFn: ({ pageParam = 1 }) =>
      searchReports({ ...params!, page: pageParam }),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => {
      if (lastPage.meta.page < lastPage.meta.total_pages) {
        return lastPage.meta.page + 1;
      }
      return undefined;
    },
    enabled: !!params?.query && params.query.length >= 2,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

/**
 * Hook for fetching trending reports.
 */
export function useTrendingReports(
  period: 'day' | 'week' | 'month' = 'week',
  limit: number = 10
) {
  return useQuery({
    queryKey: ['reports', 'trending', period, limit],
    queryFn: () => getTrendingReports(period, limit),
    staleTime: 15 * 60 * 1000, // 15 minutes
  });
}

/**
 * Hook for fetching personalized recommendations.
 */
export function useRecommendedReports(limit: number = 10) {
  return useQuery({
    queryKey: ['reports', 'recommended', limit],
    queryFn: () => getRecommendedReports(limit),
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
}

/**
 * Hook for fetching user's saved reports.
 */
export function useSavedReports() {
  return useInfiniteQuery({
    queryKey: ['reports', 'saved'],
    queryFn: ({ pageParam = 1 }) => getSavedReports(pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => {
      if (lastPage.meta.page < lastPage.meta.total_pages) {
        return lastPage.meta.page + 1;
      }
      return undefined;
    },
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

/**
 * Hook for saving a report.
 */
export function useSaveReport() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ reportId, folder, notes }: { reportId: string; folder?: string; notes?: string }) =>
      saveReport(reportId, folder, notes),
    onSuccess: (_, variables) => {
      toast.success('ذخیره شد', { description: 'گزارش به مجموعه شما اضافه شد' });
      // Invalidate relevant queries
      queryClient.invalidateQueries({ queryKey: ['reports', 'saved'] });
      queryClient.invalidateQueries({ queryKey: ['report', variables.reportId] });
    },
    onError: () => {
      toast.error('خطا', { description: 'ذخیره گزارش با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for removing a saved report.
 */
export function useUnsaveReport() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (reportId: string) => unsaveReport(reportId),
    onSuccess: (_, reportId) => {
      toast.success('حذف شد', { description: 'گزارش از مجموعه شما حذف شد' });
      queryClient.invalidateQueries({ queryKey: ['reports', 'saved'] });
      queryClient.invalidateQueries({ queryKey: ['report', reportId] });
    },
    onError: () => {
      toast.error('خطا', { description: 'حذف گزارش با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for getting PDF download URL.
 */
export function useReportPdf(reportId: string | undefined) {
  return useQuery({
    queryKey: ['report', reportId, 'pdf'],
    queryFn: () => getReportPdf(reportId!),
    enabled: false, // Only fetch on demand
  });
}

/**
 * Hook for downloading a report PDF.
 * Returns a mutation that triggers the download.
 */
export function useDownloadPdf() {
  return useMutation({
    mutationFn: async (reportId: string) => {
      const blob = await getReportPdf(reportId);
      // Create a download link from the blob
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${reportId}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    },
    onSuccess: () => {
      toast.success('دانلود', { description: 'فایل PDF دانلود شد' });
    },
    onError: () => {
      toast.error('خطا', { description: 'دانلود PDF با مشکل مواجه شد' });
    },
  });
}

/**
 * Start polling a report's data until its status or content changes.
 */
function pollReport(queryClient: ReturnType<typeof useQueryClient>, reportId: string, maxAttempts = 30) {
  let attempt = 0;
  const interval = setInterval(() => {
    attempt++;
    queryClient.invalidateQueries({ queryKey: ['report', reportId] });
    if (attempt >= maxAttempts) {
      clearInterval(interval);
    }
  }, 5000); // Poll every 5 seconds

  // Return cleanup function
  return () => clearInterval(interval);
}

/**
 * Hook for fetching full content of a report (re-crawl).
 */
export function useFetchContent() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (reportId: string) => fetchReportContent(reportId),
    onSuccess: (_, reportId) => {
      toast.success('درخواست ارسال شد', {
        description: 'دریافت متن کامل در حال انجام است...',
        duration: 10000,
      });
      // Poll report data every 5s until content changes (up to 2.5 min)
      pollReport(queryClient, reportId, 30);
    },
    onError: () => {
      toast.error('خطا', { description: 'دریافت متن کامل با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for requesting (re-)translation of a report.
 */
export function useRequestTranslation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ reportId, model }: { reportId: string; model?: string }) =>
      requestTranslation(reportId, model),
    onSuccess: (_, { reportId }) => {
      toast.success('درخواست ارسال شد', {
        description: 'ترجمه در حال انجام است...',
        duration: 10000,
      });
      // Poll report data every 5s until translation completes (up to 5 min)
      pollReport(queryClient, reportId, 60);
    },
    onError: () => {
      toast.error('خطا', { description: 'درخواست ترجمه با مشکل مواجه شد' });
    },
  });
}

/**
 * Hook for fetching available translation models.
 */
export function useAvailableModels() {
  return useQuery({
    queryKey: ['translation-models'],
    queryFn: () => getAvailableModels(),
    staleTime: 60 * 60 * 1000, // 1 hour - models don't change often
  });
}

/**
 * Helper to flatten infinite query pages into a single array.
 */
export function flattenReportPages(
  pages: PaginatedResponse<ReportListItem>[] | undefined
): ReportListItem[] {
  if (!pages) return [];
  return pages.flatMap((page) => page.data);
}
