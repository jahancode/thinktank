'use client';

import { useEffect, useState, useCallback, useRef } from 'react';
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
import { getCrawlerStatus, triggerCrawler, getTaskStatus } from '@/lib/api/admin';
import type { CrawlerSource, TaskStatus } from '@/lib/api/admin';

/** Persian names for source categories */
const CATEGORY_LABELS: Record<string, string> = {
  us_foreign_policy: 'سیاست خارجی آمریکا',
  us_domestic: 'سیاست داخلی آمریکا',
  european: 'اروپایی',
  israeli: 'اسرائیلی',
  international: 'بین‌المللی',
  middle_east: 'خاورمیانه',
};

/** Running task info per source */
interface RunningTask {
  taskId: string;
  state: TaskStatus['state'];
  result?: TaskStatus['result'];
  error?: string;
  startedAt: number;
}

export default function CrawlersPage() {
  const [sources, setSources] = useState<CrawlerSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState(false);
  // Track running tasks per source id
  const [runningTasks, setRunningTasks] = useState<Record<string, RunningTask>>({});
  const pollTimers = useRef<Record<string, ReturnType<typeof setInterval>>>({});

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

  // Auto-refresh every 10s when any task is running
  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchStatus, 10000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchStatus]);

  // Cleanup poll timers on unmount
  useEffect(() => {
    const timers = pollTimers.current;
    return () => {
      Object.values(timers).forEach(clearInterval);
    };
  }, []);

  const startPolling = useCallback((sourceId: string, taskId: string) => {
    // Clear any existing poll for this source
    if (pollTimers.current[sourceId]) {
      clearInterval(pollTimers.current[sourceId]);
    }

    pollTimers.current[sourceId] = setInterval(async () => {
      try {
        const status = await getTaskStatus(taskId);

        setRunningTasks((prev) => ({
          ...prev,
          [sourceId]: {
            ...prev[sourceId],
            state: status.state,
            result: status.result,
            error: status.error,
          },
        }));

        // Stop polling on terminal states
        if (['SUCCESS', 'FAILURE'].includes(status.state)) {
          clearInterval(pollTimers.current[sourceId]);
          delete pollTimers.current[sourceId];
          // Refresh source list to get updated stats
          fetchStatus();
          // Auto-clear completed tasks after 30s
          setTimeout(() => {
            setRunningTasks((prev) => {
              const next = { ...prev };
              delete next[sourceId];
              return next;
            });
            // Check if any tasks still running
            setRunningTasks((prev) => {
              if (Object.keys(prev).length === 0) {
                setAutoRefresh(false);
              }
              return prev;
            });
          }, 30000);
        }
      } catch {
        // Ignore poll errors silently
      }
    }, 3000);
  }, [fetchStatus]);

  const handleTrigger = async (sourceId: string) => {
    setAutoRefresh(true);
    setRunningTasks((prev) => ({
      ...prev,
      [sourceId]: {
        taskId: '',
        state: 'PENDING',
        startedAt: Date.now(),
      },
    }));

    try {
      const res = await triggerCrawler(sourceId);
      if (res.task_id) {
        setRunningTasks((prev) => ({
          ...prev,
          [sourceId]: {
            ...prev[sourceId],
            taskId: res.task_id!,
          },
        }));
        startPolling(sourceId, res.task_id);
      }
    } catch (error) {
      console.error('Failed to trigger crawler:', error);
      setRunningTasks((prev) => ({
        ...prev,
        [sourceId]: {
          ...prev[sourceId],
          state: 'FAILURE',
          error: 'Failed to queue task. Is Celery worker running?',
        },
      }));
      // Clear after 15s
      setTimeout(() => {
        setRunningTasks((prev) => {
          const next = { ...prev };
          delete next[sourceId];
          return next;
        });
      }, 15000);
    }
  };

  const handleTriggerAll = async () => {
    const runnableSources = sources.filter(
      (s) => s.is_active && s.has_parser && s.consecutive_failures < 5
    );
    for (const source of runnableSources) {
      await handleTrigger(source.id);
      // Small stagger to avoid overwhelming
      await new Promise((r) => setTimeout(r, 500));
    }
  };

  const dismissTask = (sourceId: string) => {
    if (pollTimers.current[sourceId]) {
      clearInterval(pollTimers.current[sourceId]);
      delete pollTimers.current[sourceId];
    }
    setRunningTasks((prev) => {
      const next = { ...prev };
      delete next[sourceId];
      return next;
    });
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
  const runningCount = Object.values(runningTasks).filter(
    (t) => t.state === 'PENDING' || t.state === 'STARTED'
  ).length;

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
            disabled={runningCount > 0}
          >
            <Zap className="h-3.5 w-3.5" />
            Run All Parsers
          </Button>
        </div>
      </div>

      {/* Running tasks banner */}
      {runningCount > 0 && (
        <Card className="border-blue-200 bg-blue-50/50">
          <CardContent className="p-3">
            <div className="flex items-center gap-2 text-sm text-blue-700">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span className="font-medium">
                {runningCount} crawler{runningCount > 1 ? 's' : ''} running...
              </span>
              <span className="text-blue-500 text-xs">Polling every 3s</span>
            </div>
          </CardContent>
        </Card>
      )}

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
                runningTask={runningTasks[source.id]}
                onDismiss={() => dismissTask(source.id)}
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

/** Individual source card with detailed stats and live task status */
function SourceCard({
  source,
  onTrigger,
  runningTask,
  onDismiss,
}: {
  source: CrawlerSource;
  onTrigger: (id: string) => void;
  runningTask?: RunningTask;
  onDismiss: () => void;
}) {
  const statusBadge = getStatusBadge(source);
  const categoryLabel =
    CATEGORY_LABELS[source.category || ''] ||
    source.category?.replace('_', ' ') ||
    '';

  const isRunning =
    runningTask &&
    (runningTask.state === 'PENDING' || runningTask.state === 'STARTED');

  return (
    <Card
      className={`hover:shadow-md transition-shadow ${
        isRunning
          ? 'ring-1 ring-blue-300 bg-blue-50/30'
          : runningTask?.state === 'SUCCESS'
          ? 'ring-1 ring-green-300 bg-green-50/30'
          : runningTask?.state === 'FAILURE'
          ? 'ring-1 ring-red-300 bg-red-50/30'
          : ''
      }`}
    >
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

            {/* Live task status */}
            {runningTask && (
              <TaskStatusDisplay task={runningTask} onDismiss={onDismiss} />
            )}
          </div>

          {/* Right: Actions + timing */}
          <div className="flex flex-col items-end gap-2 shrink-0">
            <Button
              size="sm"
              variant={isRunning ? 'secondary' : source.report_count > 0 ? 'outline' : 'default'}
              onClick={() => onTrigger(source.id)}
              disabled={
                !source.is_active ||
                !!isRunning ||
                source.consecutive_failures >= 5
              }
              className="gap-1.5"
            >
              {isRunning ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Play className="h-3.5 w-3.5" />
              )}
              {isRunning ? 'Crawling...' : 'Run'}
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

/** Live task status display within a source card */
function TaskStatusDisplay({
  task,
  onDismiss,
}: {
  task: RunningTask;
  onDismiss: () => void;
}) {
  const elapsed = Math.round((Date.now() - task.startedAt) / 1000);
  const elapsedStr =
    elapsed < 60
      ? `${elapsed}s`
      : `${Math.floor(elapsed / 60)}m ${elapsed % 60}s`;

  return (
    <div className="mt-2.5 p-2.5 rounded-md bg-muted/60 text-xs space-y-1.5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {(task.state === 'PENDING' || task.state === 'STARTED') && (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-600" />
              <span className="font-medium text-blue-700">
                {task.state === 'PENDING' ? 'Queued...' : 'Crawling...'}
              </span>
            </>
          )}
          {task.state === 'SUCCESS' && (
            <>
              <CheckCircle className="h-3.5 w-3.5 text-green-600" />
              <span className="font-medium text-green-700">Completed</span>
            </>
          )}
          {task.state === 'FAILURE' && (
            <>
              <XCircle className="h-3.5 w-3.5 text-red-600" />
              <span className="font-medium text-red-700">Failed</span>
            </>
          )}
          {task.state === 'RETRY' && (
            <>
              <RefreshCw className="h-3.5 w-3.5 text-orange-600" />
              <span className="font-medium text-orange-700">Retrying...</span>
            </>
          )}
          <span className="text-muted-foreground">{elapsedStr}</span>
        </div>
        {(task.state === 'SUCCESS' || task.state === 'FAILURE') && (
          <button
            onClick={onDismiss}
            className="text-muted-foreground hover:text-foreground text-xs"
          >
            dismiss
          </button>
        )}
      </div>

      {/* Success result details */}
      {task.state === 'SUCCESS' && task.result && (
        <div className="flex items-center gap-3 text-muted-foreground">
          {task.result.total_found != null && (
            <span>
              Found <span className="font-medium text-foreground">{task.result.total_found}</span>
            </span>
          )}
          {task.result.saved != null && (
            <span>
              <span className="font-medium text-green-700">+{task.result.saved}</span> new
            </span>
          )}
          {task.result.skipped != null && task.result.skipped > 0 && (
            <span>
              <span className="font-medium text-muted-foreground">{task.result.skipped}</span> duplicates
            </span>
          )}
          {task.result.status === 'error' && task.result.error && (
            <span className="text-red-600 truncate">{task.result.error}</span>
          )}
        </div>
      )}

      {/* Error details */}
      {task.state === 'FAILURE' && task.error && (
        <p className="text-red-600 truncate">{task.error}</p>
      )}
    </div>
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
