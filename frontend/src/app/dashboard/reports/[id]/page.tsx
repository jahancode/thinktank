'use client';

import { useAuthStore } from '@/lib/stores/authStore';
import { useState, useEffect, useRef } from 'react';
import { useParams } from 'next/navigation';
import { notFound } from 'next/navigation';
import { ReportDetail, ReportDetailSkeleton } from '@/components/reports/ReportDetail';
import {
  useReport,
  useSaveReport,
  useUnsaveReport,
  useSavedReports,
  useDownloadPdf,
  useFetchContent,
  useRequestTranslation,
  useAvailableModels,
  flattenReportPages,
} from '@/lib/hooks/useReports';

/**
 * Report detail page.
 * Displays full report content with bilingual toggle.
 */
export default function ReportDetailPage() {
  const params = useParams();
  const reportId = params.id as string;

  const user = useAuthStore(s => s.user);
  // Track async operations that outlast the API call
  const [waitingForContent, setWaitingForContent] = useState(false);
  const [waitingForTranslation, setWaitingForTranslation] = useState(false);
  const prevWordCount = useRef<number | null>(null);
  const prevStatus = useRef<string | null>(null);

  // Fetch report data
  const { data: report, isLoading, isError, error } = useReport(reportId);

  // Clear waiting states when the report data actually changes
  useEffect(() => {
    if (!report) return;

    // Content fetch completed: word count changed
    if (waitingForContent && prevWordCount.current !== null) {
      if ((report.word_count || 0) > prevWordCount.current) {
        setWaitingForContent(false);
      }
    }

    // Translation completed: status changed back to translated
    if (waitingForTranslation && prevStatus.current !== null) {
      if (report.status === 'translated' || report.status === 'failed') {
        setWaitingForTranslation(false);
      }
    }

    prevWordCount.current = report.word_count || 0;
    prevStatus.current = report.status;
  }, [report, waitingForContent, waitingForTranslation]);

  // Saved reports for checking if current report is saved
  const savedReportsQuery = useSavedReports();
  const savedReportIds = new Set(
    flattenReportPages(savedReportsQuery.data?.pages).map((r) => r.id)
  );
  const isSaved = savedReportIds.has(reportId);

  // Mutation hooks
  const saveReportMutation = useSaveReport();
  const unsaveReportMutation = useUnsaveReport();
  const downloadPdfMutation = useDownloadPdf();
  const fetchContentMutation = useFetchContent();
  const translateMutation = useRequestTranslation();

  // Available models query
  const { data: availableModels } = useAvailableModels();

  // Check if operations are in progress
  const isSaving =
    (saveReportMutation.isPending && saveReportMutation.variables?.reportId === reportId) ||
    (unsaveReportMutation.isPending && unsaveReportMutation.variables === reportId);
  const isDownloading = downloadPdfMutation.isPending;
  const isFetchingContent = fetchContentMutation.isPending || waitingForContent;
  const isTranslating = translateMutation.isPending || waitingForTranslation;

  // Handlers
  const handleSave = () => {
    saveReportMutation.mutate({ reportId });
  };

  const handleUnsave = () => {
    unsaveReportMutation.mutate(reportId);
  };

  const handleDownloadPdf = () => {
    downloadPdfMutation.mutate(reportId);
  };

  const handleFetchContent = () => {
    prevWordCount.current = report?.word_count || 0;
    setWaitingForContent(true);
    fetchContentMutation.mutate(reportId, { onError: () => setWaitingForContent(false) });
  };

  const handleTranslate = (model?: string) => {
    prevStatus.current = report?.status || null;
    setWaitingForTranslation(true);
    translateMutation.mutate({ reportId, model }, { onError: () => setWaitingForTranslation(false) });
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="py-6">
        <ReportDetailSkeleton />
      </div>
    );
  }

  // Error state
  if (isError) {
    // Check if it's a 404 error
    if ((error as { status?: number })?.status === 404) {
      notFound();
    }

    return (
      <div className="py-12 text-center" dir="rtl">
        <div className="text-4xl mb-4">⚠️</div>
        <h1 className="text-xl font-bold mb-2 font-vazir">خطا در دریافت گزارش</h1>
        <p className="text-muted-foreground mb-4">
          متاسفانه در دریافت اطلاعات این گزارش مشکلی پیش آمده است.
        </p>
        <button
          onClick={() => window.location.reload()}
          className="text-primary hover:underline"
        >
          تلاش مجدد
        </button>
      </div>
    );
  }

  // Not found state
  if (!report) {
    notFound();
  }

  return (
    <div className="py-6">
      <ReportDetail
        report={report}
        onSave={handleSave}
        onUnsave={handleUnsave}
        onDownloadPdf={report.status === 'translated' ? handleDownloadPdf : undefined}
        onFetchContent={user?.role !== "user" ? handleFetchContent : undefined}
        onTranslate={report.status !== "processing" && (report.status !== "translated" || user?.role !== "user") ? handleTranslate : undefined}
        availableModels={availableModels}
        isSaved={isSaved}
        isSaving={isSaving}
        isDownloading={isDownloading}
        isFetchingContent={isFetchingContent}
        isTranslating={isTranslating}
      />
    </div>
  );
}
