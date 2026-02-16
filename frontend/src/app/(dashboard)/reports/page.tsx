'use client';

import { useState, useEffect, useCallback, useMemo } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { useInView } from 'react-intersection-observer';
import { Search, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ReportCard, ReportCardSkeleton } from '@/components/reports/ReportCard';
import { ReportFilters } from '@/components/reports/ReportFilters';
import {
  useReports,
  useSearchReports,
  useSaveReport,
  useUnsaveReport,
  useSavedReports,
  flattenReportPages,
} from '@/lib/hooks/useReports';
import type { ReportFilters as ReportFiltersType, SourceBrief, TagBrief } from '@/types/api';
import { cn } from '@/lib/utils/cn';

/**
 * Reports listing page with filtering, search, and infinite scroll.
 */
export default function ReportsPage() {
  const router = useRouter();
  const searchParams = useSearchParams();

  // Initialize filters from URL params
  const [filters, setFilters] = useState<ReportFiltersType>(() => ({
    source_id: searchParams.get('source_id') || undefined,
    tag_slug: searchParams.get('tag_slug') || undefined,
    date_from: searchParams.get('date_from') || undefined,
    date_to: searchParams.get('date_to') || undefined,
    sort: (searchParams.get('sort') as ReportFiltersType['sort']) || '-published_at',
  }));

  // Search state
  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '');
  const [activeSearch, setActiveSearch] = useState(searchParams.get('q') || '');

  // Infinite scroll ref
  const { ref: loadMoreRef, inView } = useInView({
    threshold: 0,
    rootMargin: '100px',
  });

  // Data fetching hooks
  const reportsQuery = useReports(filters);
  const searchReportsQuery = useSearchReports(
    activeSearch.length >= 2 ? { query: activeSearch, ...filters } : null
  );
  const savedReportsQuery = useSavedReports();
  const saveReportMutation = useSaveReport();
  const unsaveReportMutation = useUnsaveReport();

  // Determine which query to use
  const isSearchMode = activeSearch.length >= 2;
  const activeQuery = isSearchMode ? searchReportsQuery : reportsQuery;
  const reports = flattenReportPages(activeQuery.data?.pages);

  // Get saved report IDs for quick lookup
  const savedReportIds = new Set(
    flattenReportPages(savedReportsQuery.data?.pages).map((r) => r.id)
  );

  // Fetch sources and tags from API
  const [sources, setSources] = useState<SourceBrief[]>([]);
  const [tags, setTags] = useState<TagBrief[]>([]);

  useEffect(() => {
    async function fetchFilters() {
      try {
        const [sourcesRes, tagsRes] = await Promise.all([
          import('@/lib/api/sources').then(m => m.getSources()),
          import('@/lib/api/tags').then(m => m.getTags()),
        ]);
        setSources(sourcesRes.data || []);
        setTags(tagsRes.data || []);
      } catch {
        // Silently fail - filters will be empty
      }
    }
    fetchFilters();
  }, []);

  // Update URL params when filters change
  useEffect(() => {
    const params = new URLSearchParams();
    if (filters.source_id) params.set('source_id', filters.source_id);
    if (filters.tag_slug) params.set('tag_slug', filters.tag_slug);
    if (filters.date_from) params.set('date_from', filters.date_from);
    if (filters.date_to) params.set('date_to', filters.date_to);
    if (filters.sort && filters.sort !== '-published_at') params.set('sort', filters.sort);
    if (activeSearch) params.set('q', activeSearch);

    const newUrl = params.toString() ? `?${params.toString()}` : '/dashboard/reports';
    router.replace(newUrl, { scroll: false });
  }, [filters, activeSearch, router]);

  // Load more when scrolling
  useEffect(() => {
    if (inView && activeQuery.hasNextPage && !activeQuery.isFetchingNextPage) {
      activeQuery.fetchNextPage();
    }
  }, [inView, activeQuery]);

  // Handle search submit
  const handleSearch = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    setActiveSearch(searchQuery);
  }, [searchQuery]);

  // Handle save/unsave
  const handleSave = useCallback((reportId: string) => {
    saveReportMutation.mutate({ reportId });
  }, [saveReportMutation]);

  const handleUnsave = useCallback((reportId: string) => {
    unsaveReportMutation.mutate(reportId);
  }, [unsaveReportMutation]);

  // Check if a report is being saved
  const isSaving = (reportId: string) => {
    return (
      (saveReportMutation.isPending && saveReportMutation.variables?.reportId === reportId) ||
      (unsaveReportMutation.isPending && unsaveReportMutation.variables === reportId)
    );
  };

  return (
    <div className="space-y-6" dir="rtl">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold font-vazir">گزارش‌ها</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {isSearchMode
              ? `نتایج جستجو برای "${activeSearch}"`
              : 'آخرین گزارش‌های منتشر شده از اندیشکده‌ها'}
          </p>
        </div>

        {/* Search Bar */}
        <form onSubmit={handleSearch} className="flex items-center gap-2 w-full sm:w-auto">
          <div className="relative flex-1 sm:w-64">
            <Search className="absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              type="search"
              placeholder="جستجو در گزارش‌ها..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pr-10"
            />
          </div>
          <Button type="submit" disabled={searchQuery.length < 2}>
            جستجو
          </Button>
        </form>
      </div>

      {/* Filters */}
      <ReportFilters
        filters={filters}
        onFiltersChange={setFilters}
        sources={sources}
        tags={tags}
      />

      {/* Results Count */}
      {activeQuery.data && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>
            {activeQuery.data.pages[0]?.meta.total || 0} گزارش یافت شد
          </span>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => activeQuery.refetch()}
            disabled={activeQuery.isRefetching}
            className="gap-2"
          >
            <RefreshCw className={cn('h-4 w-4', activeQuery.isRefetching && 'animate-spin')} />
            بروزرسانی
          </Button>
        </div>
      )}

      {/* Reports Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {/* Loading State */}
        {activeQuery.isLoading && (
          <>
            {[...Array(6)].map((_, i) => (
              <ReportCardSkeleton key={i} />
            ))}
          </>
        )}

        {/* Reports */}
        {!activeQuery.isLoading &&
          reports.map((report) => (
            <ReportCard
              key={report.id}
              report={report}
              onSave={handleSave}
              onUnsave={handleUnsave}
              isSaved={savedReportIds.has(report.id)}
              isSaving={isSaving(report.id)}
            />
          ))}
      </div>

      {/* Empty State */}
      {!activeQuery.isLoading && reports.length === 0 && (
        <div className="text-center py-12">
          <div className="text-4xl mb-4">📭</div>
          <h3 className="text-lg font-semibold mb-2 font-vazir">
            {isSearchMode ? 'گزارشی یافت نشد' : 'گزارشی وجود ندارد'}
          </h3>
          <p className="text-muted-foreground mb-4">
            {isSearchMode
              ? 'عبارت جستجوی دیگری را امتحان کنید یا فیلترها را تغییر دهید.'
              : 'هنوز گزارشی به سیستم اضافه نشده است.'}
          </p>
          {isSearchMode && (
            <Button
              variant="outline"
              onClick={() => {
                setSearchQuery('');
                setActiveSearch('');
              }}
            >
              پاک کردن جستجو
            </Button>
          )}
        </div>
      )}

      {/* Load More Trigger */}
      {activeQuery.hasNextPage && (
        <div ref={loadMoreRef} className="flex justify-center py-4">
          {activeQuery.isFetchingNextPage ? (
            <div className="flex items-center gap-2 text-muted-foreground">
              <RefreshCw className="h-4 w-4 animate-spin" />
              در حال بارگذاری...
            </div>
          ) : (
            <Button variant="outline" onClick={() => activeQuery.fetchNextPage()}>
              نمایش بیشتر
            </Button>
          )}
        </div>
      )}

      {/* Error State */}
      {activeQuery.isError && (
        <div className="text-center py-8 text-destructive">
          <p className="mb-4">خطا در دریافت گزارش‌ها</p>
          <Button variant="outline" onClick={() => activeQuery.refetch()}>
            تلاش مجدد
          </Button>
        </div>
      )}
    </div>
  );
}
