'use client';

import { useParams } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { useInView } from 'react-intersection-observer';
import { useEffect } from 'react';
import {
  ArrowRight,
  Globe,
  ExternalLink,
  Clock,
  RefreshCw,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { ReportCard, ReportCardSkeleton } from '@/components/reports/ReportCard';
import { useSource, CATEGORY_LABELS } from '@/lib/hooks/useSources';
import {
  useReports,
  useSaveReport,
  useUnsaveReport,
  useSavedReports,
  flattenReportPages,
} from '@/lib/hooks/useReports';
import { formatDistanceToNow } from 'date-fns';
import { faIR } from 'date-fns/locale';
import { cn } from '@/lib/utils/cn';

/**
 * Source detail page - shows source info and its reports.
 */
export default function SourceDetailPage() {
  const params = useParams();
  const slug = params.slug as string;

  // Fetch source details
  const { data: source, isLoading: sourceLoading, isError: sourceError } = useSource(slug);

  // Fetch reports from this source
  const reportsQuery = useReports({
    source_id: source?.id,
    per_page: 12,
  });
  const reports = flattenReportPages(reportsQuery.data?.pages);

  // Saved reports for checking saved status
  const savedReportsQuery = useSavedReports();
  const savedReportIds = new Set(
    flattenReportPages(savedReportsQuery.data?.pages).map((r) => r.id)
  );

  // Save/unsave mutations
  const saveReportMutation = useSaveReport();
  const unsaveReportMutation = useUnsaveReport();

  // Infinite scroll
  const { ref: loadMoreRef, inView } = useInView({
    threshold: 0,
    rootMargin: '100px',
  });

  useEffect(() => {
    if (inView && reportsQuery.hasNextPage && !reportsQuery.isFetchingNextPage) {
      reportsQuery.fetchNextPage();
    }
  }, [inView, reportsQuery]);

  // Loading state
  if (sourceLoading) {
    return (
      <div className="space-y-6" dir="rtl">
        <div className="flex items-center gap-4">
          <Skeleton className="w-16 h-16 rounded-lg" />
          <div>
            <Skeleton className="h-8 w-48 mb-2" />
            <Skeleton className="h-4 w-32" />
          </div>
        </div>
        <Skeleton className="h-20 w-full" />
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <ReportCardSkeleton key={i} />
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (sourceError || !source) {
    return (
      <div className="text-center py-12" dir="rtl">
        <div className="text-4xl mb-4">❌</div>
        <h3 className="text-lg font-semibold mb-2 font-vazir">
          اندیشکده یافت نشد
        </h3>
        <p className="text-muted-foreground mb-4">
          اندیشکده مورد نظر وجود ندارد یا حذف شده است.
        </p>
        <Link href="/dashboard/sources">
          <Button>
            <ArrowRight className="w-4 h-4 ml-2" />
            بازگشت به لیست
          </Button>
        </Link>
      </div>
    );
  }

  const categoryLabel = source.category
    ? CATEGORY_LABELS[source.category] || source.category
    : null;

  const lastCrawled = source.last_crawled_at
    ? formatDistanceToNow(new Date(source.last_crawled_at), {
        addSuffix: true,
        locale: faIR,
      })
    : null;

  const handleSave = (reportId: string) => {
    saveReportMutation.mutate({ reportId });
  };

  const handleUnsave = (reportId: string) => {
    unsaveReportMutation.mutate(reportId);
  };

  const isSaving = (reportId: string) => {
    return (
      (saveReportMutation.isPending &&
        saveReportMutation.variables?.reportId === reportId) ||
      (unsaveReportMutation.isPending &&
        unsaveReportMutation.variables === reportId)
    );
  };

  return (
    <div className="space-y-6" dir="rtl">
      {/* Back Button */}
      <Link
        href="/dashboard/sources"
        className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors"
      >
        <ArrowRight className="w-4 h-4" />
        بازگشت به اندیشکده‌ها
      </Link>

      {/* Source Header */}
      <Card className="p-6">
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Logo */}
          <div className="relative w-20 h-20 rounded-lg overflow-hidden bg-muted flex-shrink-0">
            {source.logo_url ? (
              <Image
                src={source.logo_url}
                alt={source.name}
                fill
                className="object-contain"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-muted-foreground">
                <Globe className="w-10 h-10" />
              </div>
            )}
          </div>

          {/* Info */}
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <h1 className="text-2xl font-bold font-vazir">{source.name}</h1>
              {categoryLabel && (
                <Badge variant="secondary">{categoryLabel}</Badge>
              )}
              {source.country && (
                <Badge variant="outline">{source.country}</Badge>
              )}
            </div>

            {source.description && (
              <p className="text-muted-foreground mb-3">{source.description}</p>
            )}

            <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
              {/* Website Link */}
              <a
                href={source.base_url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 hover:text-foreground transition-colors"
              >
                <ExternalLink className="w-4 h-4" />
                وب‌سایت
              </a>

              {/* Last Crawled */}
              {lastCrawled && (
                <span className="flex items-center gap-1">
                  <Clock className="w-4 h-4" />
                  آخرین بروزرسانی: {lastCrawled}
                </span>
              )}
            </div>
          </div>
        </div>
      </Card>

      {/* Reports Section */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold font-vazir">گزارش‌ها</h2>
          {reportsQuery.data && (
            <span className="text-sm text-muted-foreground">
              {reportsQuery.data.pages[0]?.meta.total || 0} گزارش
            </span>
          )}
        </div>

        {/* Reports Grid */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {/* Loading */}
          {reportsQuery.isLoading && (
            <>
              {[...Array(6)].map((_, i) => (
                <ReportCardSkeleton key={i} />
              ))}
            </>
          )}

          {/* Reports */}
          {!reportsQuery.isLoading &&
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
        {!reportsQuery.isLoading && reports.length === 0 && (
          <div className="text-center py-12">
            <div className="text-4xl mb-4">📭</div>
            <h3 className="text-lg font-semibold mb-2 font-vazir">
              گزارشی وجود ندارد
            </h3>
            <p className="text-muted-foreground">
              هنوز گزارشی از این اندیشکده منتشر نشده است.
            </p>
          </div>
        )}

        {/* Load More */}
        {reportsQuery.hasNextPage && (
          <div ref={loadMoreRef} className="flex justify-center py-4 mt-4">
            {reportsQuery.isFetchingNextPage ? (
              <div className="flex items-center gap-2 text-muted-foreground">
                <RefreshCw className="h-4 w-4 animate-spin" />
                در حال بارگذاری...
              </div>
            ) : (
              <Button
                variant="outline"
                onClick={() => reportsQuery.fetchNextPage()}
              >
                نمایش بیشتر
              </Button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
