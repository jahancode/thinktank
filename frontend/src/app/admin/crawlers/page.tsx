'use client';

import { useEffect, useState, useCallback } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Play,
  Loader2,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Globe,
  FileText,
  Languages,
  ExternalLink,
  Zap,
  Ban,
} from 'lucide-react';
import { getCrawlerStatus, triggerCrawler } from '@/lib/api/admin';
import type { CrawlerSource } from '@/lib/api/admin';

/** Persian names for source categories */
const CATEGORY_LABELS: Record<string, string> = {
  us_foreign_policy: 'سیاست خارجی آمریکا',
  us_domestic: 'سیاست داخلی آمریکا',
  european: 'اروپایی',
  israeli: 'اسرائیلی',
  international: 'بین‌المللی',
  middle_east: 'خاورمیانه',
};

export default function CrawlersPage() {
  const [sources, setSources] = useState<CrawlerSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggeringId, setTriggeringId] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(false);

  const fetchStatus = useCallback(async () => {
    try {
      const data = await getCrawlerStatus();
      setSources(data);
    } catch (error) {
      console.error('Failed to fetch crawler status:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  // Auto-refresh every 10s when a crawl is running
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchStatus, 10000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchStatus]);

  const handleTrigger = async (sourceId: string) => {
    setTriggeringId(sourceId);
    setAutoRefresh(true);
    try {
      await triggerCrawler(sourceId);
      setTimeout(fetchStatus, 3000);
      // Stop auto-refresh after 5 min
      setTimeout(() => setAutoRefresh(false), 300000);
    } catch (error) {
      console.error('Failed to trigger crawler:', error);
    } finally {
      setTriggeringId(null);
    }
  };

  const handleTriggerAll = async () => {
    const runnableSources = sources.filter(
      (s) => s.is_active && s.has_parser && s.consecutive_failures < 5
    );
    setAutoRefresh(true);
    for (const source of runnableSources) {
      try {
        await triggerCrawler(source.id);
      } catch {
        // continue with next
      }
    }
    setTimeout(fetchStatus, 3000);
    setTimeout(() => setAutoRefresh(false), 300000);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const withParser = sources.filter((s) => s.has_parser);
  const withoutParser = sources.filter((s) => !s.has_parser);
  const activeCount = withParser.filter((s) => s.is_active).length;
  const healthyCount = withParser.filter(
    (s) => s.is_active && s.consecutive_failures === 0 && s.last_success_at
  ).length;
  const totalReports = sources.reduce((sum, s) => sum + s.report_count, 0);
  const totalFull = sources.reduce((sum, s) => sum + s.full_count, 0);
  const totalTranslated = sources.reduce((sum, s) => sum + s.translated_count, 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Crawler Management</h1>
          <p className="text-muted-foreground text-sm mt-1">
            {activeCount} active / {healthyCount} healthy / {withParser.length} with parser / {sources.length} total sources
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={fetchStatus}
            className="gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
          <Button
            size="sm"
            onClick={handleTriggerAll}
            className="gap-1.5"
          >
            <Zap className="h-3.5 w-3.5" />
            Run All Parsers
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <SummaryCard
          label="Total Reports"
          value={totalReports}
          sub={`${totalFull} full / ${totalReports - totalFull} summary`}
          icon={<FileText className="h-4 w-4 text-blue-500" />}
        />
        <SummaryCard
          label="Translated"
          value={totalTranslated}
          sub={`${totalReports - totalTranslated} remaining`}
          icon={<Languages className="h-4 w-4 text-green-500" />}
        />
        <SummaryCard
          label="Active Parsers"
          value={withParser.length}
          sub={`${withoutParser.length} sources without parser`}
          icon={<Globe className="h-4 w-4 text-purple-500" />}
        />
        <SummaryCard
          label="Healthy"
          value={healthyCount}
          sub={`of ${activeCount} active sources`}
          icon={<CheckCircle className="h-4 w-4 text-emerald-500" />}
        />
      </div>

      {/* Active Sources with Parsers */}
      <div>
        <h2 className="text-lg font-semibold mb-3">
          Active Sources
          <span className="text-sm font-normal text-muted-foreground ml-2">
            ({withParser.length} with parser)
          </span>
        </h2>
        <div className="grid gap-3">
          {withParser
            .sort((a, b) => b.report_count - a.report_count)
            .map((source) => (
              <SourceCard
                key={source.id}
                source={source}
                onTrigger={handleTrigger}
                isTriggering={triggeringId === source.id}
              />
            ))}
        </div>
      </div>

      {/* Sources without Parsers */}
      {withoutParser.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold mb-3 text-muted-foreground">
            Sources Without Parser
            <span className="text-sm font-normal ml-2">
              ({withoutParser.length})
            </span>
          </h2>
          <Card>
            <CardContent className="p-4">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {withoutParser
                  .sort((a, b) => a.name.localeCompare(b.name))
                  .map((source) => (
                    <div
                      key={source.id}
                      className="flex items-center gap-3 p-2 rounded-md bg-muted/30"
                    >
                      <Ban className="h-4 w-4 text-muted-foreground flex-shrink-0" />
                      <div className="min-w-0">
                        <div className="text-sm font-medium truncate">
                          {source.name}
                        </div>
                        <div className="text-xs text-muted-foreground flex items-center gap-1">
                          <span>{source.slug}</span>
                          {source.category && (
                            <>
                              <span className="font-vazir">
                                {CATEGORY_LABELS[source.category] || source.category.replace('_', ' ')}
                              </span>
                            </>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {autoRefresh && (
        <div className="text-center text-xs text-muted-foreground animate-pulse">
          Auto-refreshing every 10 seconds...
        </div>
      )}
    </div>
  );
}

/** Summary stat card */
function SummaryCard({
  label,
  value,
  sub,
  icon,
}: {
  label: string;
  value: number;
  sub: string;
  icon: React.ReactNode;
}) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-center gap-2 mb-1">
          {icon}
          <span className="text-xs text-muted-foreground">{label}</span>
        </div>
        <div className="text-2xl font-bold">{value.toLocaleString()}</div>
        <div className="text-xs text-muted-foreground mt-0.5">{sub}</div>
      </CardContent>
    </Card>
  );
}

/** Individual source card with detailed stats */
function SourceCard({
  source,
  onTrigger,
  isTriggering,
}: {
  source: CrawlerSource;
  onTrigger: (id: string) => void;
  isTriggering: boolean;
}) {
  const statusBadge = getStatusBadge(source);
  const categoryLabel =
    CATEGORY_LABELS[source.category || ''] ||
    source.category?.replace('_', ' ') ||
    '';

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          {/* Left: Source info */}
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-semibold text-sm">{source.name}</h3>
              {statusBadge}
              {categoryLabel && (
                <span className="text-xs text-muted-foreground font-vazir">
                  {categoryLabel}
                </span>
              )}
            </div>
            <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
              <span className="font-mono">{source.slug}</span>
              <a
                href={source.base_url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-0.5 hover:text-foreground transition-colors"
              >
                <ExternalLink className="h-3 w-3" />
                <span className="truncate max-w-[200px]">
                  {source.base_url.replace('https://', '')}
                </span>
              </a>
            </div>

            {/* Stats row */}
            <div className="flex items-center gap-4 mt-2.5 flex-wrap">
              {source.report_count > 0 ? (
                <>
                  <StatPill
                    label="Reports"
                    value={source.report_count}
                    className="text-blue-700 bg-blue-50"
                  />
                  <StatPill
                    label="Full"
                    value={source.full_count}
                    className="text-emerald-700 bg-emerald-50"
                  />
                  {source.summary_count > 0 && (
                    <StatPill
                      label="Summary"
                      value={source.summary_count}
                      className="text-amber-700 bg-amber-50"
                    />
                  )}
                  <StatPill
                    label={
                      <>
                        <span className="font-vazir">ترجمه</span>
                      </>
                    }
                    value={source.translated_count}
                    className="text-purple-700 bg-purple-50"
                  />
                  {source.pending_count > 0 && (
                    <StatPill
                      label={
                        <>
                          <span className="font-vazir">در انتظار</span>
                        </>
                      }
                      value={source.pending_count}
                      className="text-orange-700 bg-orange-50"
                    />
                  )}
                  {source.failed_count > 0 && (
                    <StatPill
                      label="Failed"
                      value={source.failed_count}
                      className="text-red-700 bg-red-50"
                    />
                  )}
                  {source.avg_word_count > 0 && (
                    <span className="text-xs text-muted-foreground">
                      ~{source.avg_word_count.toLocaleString()} avg words
                    </span>
                  )}
                </>
              ) : (
                <span className="text-xs text-muted-foreground italic">
                  {source.last_crawled_at
                    ? 'No reports found'
                    : 'Not crawled yet'}
                </span>
              )}
            </div>
          </div>

          {/* Right: Actions + timing */}
          <div className="flex flex-col items-end gap-2 shrink-0">
            <Button
              size="sm"
              variant={source.report_count > 0 ? 'outline' : 'default'}
              onClick={() => onTrigger(source.id)}
              disabled={
                !source.is_active ||
                isTriggering ||
                source.consecutive_failures >= 5
              }
              className="gap-1.5"
            >
              {isTriggering ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Play className="h-3.5 w-3.5" />
              )}
              {isTriggering ? 'Running...' : 'Run'}
            </Button>
            <span className="text-[11px] text-muted-foreground whitespace-nowrap">
              {source.last_crawled_at
                ? formatRelativeTime(source.last_crawled_at)
                : 'Never run'}
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

/** Small stat pill */
function StatPill({
  label,
  value,
  className = '',
}: {
  label: React.ReactNode;
  value: number;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${className}`}
    >
      <span className="font-mono font-bold">{value}</span>
      <span className="opacity-80">{label}</span>
    </span>
  );
}

function getStatusBadge(source: CrawlerSource) {
  if (!source.is_active) {
    return <Badge variant="secondary">Disabled</Badge>;
  }
  if (source.consecutive_failures >= 5) {
    return (
      <Badge variant="destructive" className="gap-1">
        <XCircle className="h-3 w-3" />
        Circuit Breaker
      </Badge>
    );
  }
  if (source.consecutive_failures > 0) {
    return (
      <Badge variant="outline" className="text-yellow-600 border-yellow-600 gap-1">
        <AlertTriangle className="h-3 w-3" />
        {source.consecutive_failures} failures
      </Badge>
    );
  }
  if (source.last_success_at) {
    return (
      <Badge variant="default" className="bg-green-600 gap-1">
        <CheckCircle className="h-3 w-3" />
        <span className="font-vazir">سالم</span>
      </Badge>
    );
  }
  return <Badge variant="secondary">Not crawled</Badge>;
}

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMin < 1) return 'Just now';
  if (diffMin < 60) return `${diffMin}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
}
