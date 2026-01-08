/**
 * React Query hooks for sources data fetching.
 */

import { useQuery } from '@tanstack/react-query';
import { getSources, getSource } from '@/lib/api/sources';

/**
 * Hook for fetching all sources.
 */
export function useSources(params?: { category?: string; is_active?: boolean }) {
  return useQuery({
    queryKey: ['sources', params],
    queryFn: () => getSources(params),
    staleTime: 30 * 60 * 1000, // 30 minutes - sources don't change often
  });
}

/**
 * Hook for fetching a single source by slug or ID.
 */
export function useSource(slugOrId: string | undefined) {
  return useQuery({
    queryKey: ['source', slugOrId],
    queryFn: () => getSource(slugOrId!),
    enabled: !!slugOrId,
    staleTime: 30 * 60 * 1000, // 30 minutes
  });
}

/**
 * Hook for getting sources grouped by category.
 */
export function useSourcesByCategory() {
  const { data, ...rest } = useSources({ is_active: true });

  const groupedSources = data?.data?.reduce((acc, source) => {
    const category = source.category || 'other';
    if (!acc[category]) {
      acc[category] = [];
    }
    acc[category].push(source);
    return acc;
  }, {} as Record<string, typeof data.data>);

  return {
    ...rest,
    data: data?.data,
    groupedSources,
  };
}

// Category labels in Persian
export const CATEGORY_LABELS: Record<string, string> = {
  us_domestic: 'سیاست داخلی آمریکا',
  us_foreign_policy: 'سیاست خارجی آمریکا',
  european: 'اروپایی',
  israeli: 'اسرائیلی',
  other: 'سایر',
};
