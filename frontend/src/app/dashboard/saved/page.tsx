'use client';

import { useEffect } from 'react';
import { useInView } from 'react-intersection-observer';
import { Bookmark, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ReportCard, ReportCardSkeleton } from '@/components/reports/ReportCard';
import {
  useSavedReports,
  useUnsaveReport,
  flattenReportPages,
} from '@/lib/hooks/useReports';
import { cn } from '@/lib/utils/cn';
import { SavedNotesForm } from '@/components/reports/SavedNotesForm';

/**
 * Saved reports page - user's bookmarked reports.
 */
export default function SavedReportsPage() {
  // Fetch saved reports
  const {
    data,
    isLoading,
    isError,
    refetch,
    isRefetching,
    hasNextPage,
    fetchNextPage,
    isFetchingNextPage,
  } = useSavedReports();

  const reports = flattenReportPages(data?.pages);
  const savedReportIds = new Set(reports.map((r) => r.id));

  // Unsave mutation
  const unsaveReportMutation = useUnsaveReport();

  // Infinite scroll
  const { ref: loadMoreRef, inView } = useInView({
    threshold: 0,
    rootMargin: '100px',
  });

  useEffect(() => {
    if (inView && hasNextPage && !isFetchingNextPage) {
      fetchNextPage();
    }
  }, [inView, hasNextPage, isFetchingNextPage, fetchNextPage]);

  // Handle unsave (remove from saved)
  const handleUnsave = (reportId: string) => {
    unsaveReportMutation.mutate(reportId);
  };

  // Check if a report is being unsaved
  const isSaving = (reportId: string) => {
    return (
      unsaveReportMutation.isPending &&
      unsaveReportMutation.variables === reportId
    );
  };

  return (
    <div className="space-y-6" dir="rtl">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold font-vazir flex items-center gap-2">
            <Bookmark className="w-6 h-6" />
            گزارش‌های ذخیره شده
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            گزارش‌هایی که ذخیره کرده‌اید
          </p>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          disabled={isRefetching}
          className="gap-2"
        >
          <RefreshCw className={cn('h-4 w-4', isRefetching && 'animate-spin')} />
          بروزرسانی
        </Button>
      </div>

      {/* Results Count */}
      {data && !isLoading && (
        <p className="text-sm text-muted-foreground">
          {data.pages[0]?.meta.total || 0} گزارش ذخیره شده
        </p>
      )}

      {/* Reports Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {/* Loading State */}
        {isLoading && (
          <>
            {[...Array(6)].map((_, i) => (
              <ReportCardSkeleton key={i} />
            ))}
          </>
        )}

        {/* Reports */}
        {!isLoading &&
          reports.map((report) => (
            <div key={report.id} className="space-y-2"><ReportCard
              report={report}
              onSave={() => {}} // Already saved, no-op
              onUnsave={handleUnsave}
              isSaved={true} // All reports on this page are saved
              isSaving={isSaving(report.id)}
            /><SavedNotesForm report={report}/></div>
          ))}
      </div>

      {/* Empty State */}
      {!isLoading && reports.length === 0 && (
        <div className="text-center py-12">
          <div className="text-4xl mb-4">🔖</div>
          <h3 className="text-lg font-semibold mb-2 font-vazir">
            گزارشی ذخیره نشده
          </h3>
          <p className="text-muted-foreground mb-4">
            هنوز گزارشی را ذخیره نکرده‌اید. برای ذخیره کردن گزارش‌ها، روی آیکون
            نشانک کلیک کنید.
          </p>
          <Button variant="outline" asChild>
            <a href="/dashboard/reports">مشاهده گزارش‌ها</a>
          </Button>
        </div>
      )}

      {/* Load More */}
      {hasNextPage && (
        <div ref={loadMoreRef} className="flex justify-center py-4">
          {isFetchingNextPage ? (
            <div className="flex items-center gap-2 text-muted-foreground">
              <RefreshCw className="h-4 w-4 animate-spin" />
              در حال بارگذاری...
            </div>
          ) : (
            <Button variant="outline" onClick={() => fetchNextPage()}>
              نمایش بیشتر
            </Button>
          )}
        </div>
      )}

      {/* Error State */}
      {isError && (
        <div className="text-center py-8 text-destructive">
          <p className="mb-4">خطا در دریافت گزارش‌های ذخیره شده</p>
          <Button variant="outline" onClick={() => refetch()}>
            تلاش مجدد
          </Button>
        </div>
      )}
    </div>
  );
}
