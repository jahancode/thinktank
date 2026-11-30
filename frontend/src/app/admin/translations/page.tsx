'use client';

import { useEffect, useState, useCallback } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Play,
  Loader2,
  CheckCircle,
  XCircle,
  Clock,
  RefreshCw,
  Languages,
  Zap,
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  FileText,
} from 'lucide-react';
import {
  getTranslations,
  getTranslationStats,
  translateReport,
  translateBatch,
  getCrawlerStatus,
} from '@/lib/api/admin';
import type { TranslationReport, TranslationStats, CrawlerSource } from '@/lib/api/admin';

type StatusFilter = 'all' | 'pending' | 'processing' | 'translated' | 'failed';

export default function TranslationsPage() {
  const [reports, setReports] = useState<TranslationReport[]>([]);
  const [stats, setStats] = useState<TranslationStats | null>(null);
  const [sources, setSources] = useState<CrawlerSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [sourceFilter, setSourceFilter] = useState<string>('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [translatingId, setTranslatingId] = useState<string | null>(null);
  const [batchRunning, setBatchRunning] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [batchModel, setBatchModel] = useState<string>('');

  const perPage = 20;

  const fetchData = useCallback(async () => {
    try {
      const [translationsRes, statsRes] = await Promise.all([
        getTranslations({
          status: statusFilter === 'all' ? undefined : statusFilter,
          source_id: sourceFilter || undefined,
          page,
          per_page: perPage,
        }),
        getTranslationStats(),
      ]);
      setReports(translationsRes.data);
      setTotalPages(translationsRes.meta.total_pages);
      setTotal(translationsRes.meta.total);
      setStats(statsRes);
    } catch (error) {
      console.error('Failed to fetch translations:', error);
    } finally {
      setLoading(false);
    }
  }, [statusFilter, sourceFilter, page]);

  // Load sources once
  useEffect(() => {
    getCrawlerStatus()
      .then((data) => setSources(data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    fetchData();
  }, [fetchData]);

  // Auto-refresh when batch is running
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchData]);

  const handleTranslate = async (reportId: string) => {
    setTranslatingId(reportId);
    try {
      const result = await translateReport(reportId, batchModel || undefined);
      if (result.success) {
        await fetchData();
      } else {
        alert(result.message);
        await fetchData();
      }
    } catch (error: any) {
      alert(error?.response?.data?.detail || 'Translation failed');
      await fetchData();
    } finally {
      setTranslatingId(null);
    }
  };

  const handleBatchTranslate = async (limit: number) => {
    setBatchRunning(true);
    setAutoRefresh(true);
    try {
      const result = await translateBatch({
        source_id: sourceFilter || undefined,
        model: batchModel || undefined,
        limit,
      });
      if (!result.success) {
        alert(result.message);
      }
      // Auto-refresh will pick up changes
      setTimeout(fetchData, 2000);
      // Stop auto-refresh after 10 min
      setTimeout(() => setAutoRefresh(false), 600000);
    } catch (error: any) {
      alert(error?.response?.data?.detail || 'Batch translation failed');
    } finally {
      setBatchRunning(false);
    }
  };

  if (loading && !reports.length) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const progressPercent =
    stats && stats.total > 0
      ? Math.round((stats.translated / stats.total) * 100)
      : 0;

  // Sources with reports for filter dropdown
  const sourcesWithReports = sources
    .filter((s) => s.report_count > 0)
    .sort((a, b) => b.report_count - a.report_count);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Translation Management</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Translate reports from English to Persian
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => { setLoading(true); fetchData(); }}
            className="gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="space-y-3">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <StatCard
              label="Total"
              value={stats.total}
              icon={<FileText className="h-4 w-4 text-blue-500" />}
            />
            <StatCard
              label="Pending"
              value={stats.pending}
              icon={<Clock className="h-4 w-4 text-orange-500" />}
              highlight={stats.pending > 0}
            />
            <StatCard
              label="Processing"
              value={stats.processing}
              icon={<Loader2 className="h-4 w-4 text-blue-500 animate-spin" />}
            />
            <StatCard
              label="Translated"
              value={stats.translated}
              icon={<CheckCircle className="h-4 w-4 text-green-500" />}
            />
            <StatCard
              label="Failed"
              value={stats.failed}
              icon={<XCircle className="h-4 w-4 text-red-500" />}
              highlight={stats.failed > 0}
            />
          </div>

          {/* Progress bar */}
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium">Translation Progress</span>
                <span className="text-sm text-muted-foreground">
                  {stats.translated} / {stats.total} ({progressPercent}%)
                </span>
              </div>
              <Progress value={progressPercent} className="h-2" />
            </CardContent>
          </Card>
        </div>
      )}

      {/* Batch Actions */}
      <Card>
        <CardContent className="p-4">
          <div className="flex items-center gap-3 flex-wrap">
            <span className="text-sm font-medium">Batch Translate:</span>
            <input
              type="text"
              placeholder="Model override (optional)"
              value={batchModel}
              onChange={(e) => setBatchModel(e.target.value)}
              className="px-3 py-1.5 text-sm border rounded-md w-64 bg-background"
            />
            {[5, 10, 25, 50].map((n) => (
              <Button
                key={n}
                size="sm"
                variant="outline"
                onClick={() => handleBatchTranslate(n)}
                disabled={batchRunning || (stats?.pending === 0)}
                className="gap-1.5"
              >
                {batchRunning ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Zap className="h-3.5 w-3.5" />
                )}
                {n} reports
              </Button>
            ))}
            {autoRefresh && (
              <span className="text-xs text-muted-foreground animate-pulse ml-2">
                Auto-refreshing...
              </span>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Filters */}
      <div className="flex items-center gap-3 flex-wrap">
        {/* Status filter tabs */}
        <div className="flex gap-1 bg-muted rounded-lg p-1">
          {(['all', 'pending', 'processing', 'translated', 'failed'] as StatusFilter[]).map(
            (s) => (
              <button
                key={s}
                onClick={() => { setStatusFilter(s); setPage(1); }}
                className={`px-3 py-1.5 text-xs rounded-md transition-colors ${
                  statusFilter === s
                    ? 'bg-background shadow text-foreground font-medium'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
              >
                {s === 'all' ? 'All' : s.charAt(0).toUpperCase() + s.slice(1)}
                {s !== 'all' && stats && (
                  <span className="ml-1 opacity-70">
                    ({stats[s as keyof Omit<TranslationStats, 'total'>]})
                  </span>
                )}
              </button>
            )
          )}
        </div>

        {/* Source filter */}
        <select
          value={sourceFilter}
          onChange={(e) => { setSourceFilter(e.target.value); setPage(1); }}
          className="px-3 py-1.5 text-sm border rounded-md bg-background"
        >
          <option value="">All sources</option>
          {sourcesWithReports.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name} ({s.report_count})
            </option>
          ))}
        </select>

        <span className="text-sm text-muted-foreground ml-auto">
          {total} reports
        </span>
      </div>

      {/* Reports Table */}
      <div className="space-y-2">
        {reports.map((report) => (
          <ReportRow
            key={report.id}
            report={report}
            onTranslate={handleTranslate}
            isTranslating={translatingId === report.id}
            model={batchModel}
          />
        ))}
        {reports.length === 0 && (
          <Card>
            <CardContent className="p-8 text-center text-muted-foreground">
              No reports found with current filters.
            </CardContent>
          </Card>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page <= 1}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page >= totalPages}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  icon,
  highlight,
}: {
  label: string;
  value: number;
  icon: React.ReactNode;
  highlight?: boolean;
}) {
  return (
    <Card className={highlight ? 'ring-1 ring-orange-300' : ''}>
      <CardContent className="p-3">
        <div className="flex items-center gap-2 mb-0.5">
          {icon}
          <span className="text-xs text-muted-foreground">{label}</span>
        </div>
        <div className="text-xl font-bold">{value.toLocaleString()}</div>
      </CardContent>
    </Card>
  );
}

function ReportRow({
  report,
  onTranslate,
  isTranslating,
  model,
}: {
  report: TranslationReport;
  onTranslate: (id: string) => void;
  isTranslating: boolean;
  model: string;
}) {
  const statusBadge = getStatusBadge(report.status);

  return (
    <Card className="hover:shadow-sm transition-shadow">
      <CardContent className="p-3">
        <div className="flex items-start justify-between gap-3">
          {/* Left: Report info */}
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-medium truncate max-w-[500px]">
                {report.title_en || 'No title'}
              </h3>
              {statusBadge}
            </div>

            <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground flex-wrap">
              {report.source_name && (
                <span className="font-medium">{report.source_name}</span>
              )}
              {report.word_count && (
                <span>{report.word_count.toLocaleString()} words</span>
              )}
              {report.translation_model && (
                <span className="font-mono text-[11px]">
                  {report.translation_model}
                </span>
              )}
              {report.translation_cost != null && report.translation_cost > 0 && (
                <span className="text-green-600">
                  ${report.translation_cost.toFixed(4)}
                </span>
              )}
              {report.published_at && (
                <span>{new Date(report.published_at).toLocaleDateString()}</span>
              )}
            </div>

            {/* Persian title preview if translated */}
            {report.title_fa && (
              <p className="text-sm text-muted-foreground mt-1 font-vazir truncate max-w-[500px]" dir="rtl">
                {report.title_fa}
              </p>
            )}

            {/* Error message if failed */}
            {report.processing_error && (
              <p className="text-xs text-red-500 mt-1 flex items-center gap-1">
                <AlertTriangle className="h-3 w-3 flex-shrink-0" />
                <span className="truncate">{report.processing_error}</span>
              </p>
            )}
          </div>

          {/* Right: Translate button */}
          <div className="shrink-0">
            {(report.status === 'pending' || report.status === 'failed') && (
              <Button
                size="sm"
                variant={report.status === 'failed' ? 'destructive' : 'default'}
                onClick={() => onTranslate(report.id)}
                disabled={isTranslating}
                className="gap-1.5"
              >
                {isTranslating ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Languages className="h-3.5 w-3.5" />
                )}
                {isTranslating ? 'Translating...' : report.status === 'failed' ? 'Retry' : 'Translate'}
              </Button>
            )}
            {report.status === 'processing' && (
              <Badge variant="outline" className="gap-1 text-blue-600">
                <Loader2 className="h-3 w-3 animate-spin" />
                Processing
              </Badge>
            )}
            {report.status === 'translated' && (
              <Badge variant="default" className="bg-green-600 gap-1">
                <CheckCircle className="h-3 w-3" />
                Done
              </Badge>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function getStatusBadge(status: string) {
  switch (status) {
    case 'pending':
      return (
        <Badge variant="outline" className="text-orange-600 border-orange-300 gap-1">
          <Clock className="h-3 w-3" />
          Pending
        </Badge>
      );
    case 'processing':
      return (
        <Badge variant="outline" className="text-blue-600 border-blue-300 gap-1">
          <Loader2 className="h-3 w-3 animate-spin" />
          Processing
        </Badge>
      );
    case 'translated':
      return (
        <Badge variant="default" className="bg-green-600 gap-1">
          <CheckCircle className="h-3 w-3" />
          Translated
        </Badge>
      );
    case 'failed':
      return (
        <Badge variant="destructive" className="gap-1">
          <XCircle className="h-3 w-3" />
          Failed
        </Badge>
      );
    default:
      return <Badge variant="secondary">{status}</Badge>;
  }
}
