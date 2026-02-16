'use client';

import { useEffect, useState, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Play,
  Loader2,
  CheckCircle,
  AlertTriangle,
  Clock,
  XCircle,
} from 'lucide-react';
import { getCrawlerStatus, triggerCrawler } from '@/lib/api/admin';
import type { CrawlerSource } from '@/lib/api/admin';

export default function CrawlersPage() {
  const [sources, setSources] = useState<CrawlerSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggeringId, setTriggeringId] = useState<string | null>(null);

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

  const handleTrigger = async (sourceId: string) => {
    setTriggeringId(sourceId);
    try {
      await triggerCrawler(sourceId);
      // Refresh status after a short delay
      setTimeout(fetchStatus, 2000);
    } catch (error) {
      console.error('Failed to trigger crawler:', error);
    } finally {
      setTriggeringId(null);
    }
  };

  const getStatusBadge = (source: CrawlerSource) => {
    if (!source.is_active) {
      return <Badge variant="secondary">Disabled</Badge>;
    }
    if (source.consecutive_failures >= 5) {
      return <Badge variant="destructive">Circuit Breaker</Badge>;
    }
    if (source.consecutive_failures > 0) {
      return (
        <Badge variant="outline" className="text-yellow-600 border-yellow-600">
          {source.consecutive_failures} failures
        </Badge>
      );
    }
    if (source.last_success_at) {
      return <Badge variant="default" className="bg-green-600">Healthy</Badge>;
    }
    return <Badge variant="secondary">Not crawled</Badge>;
  };

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return 'Never';
    const date = new Date(dateStr);
    const now = new Date();
    const diffHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60));

    if (diffHours < 1) return 'Just now';
    if (diffHours < 24) return `${diffHours}h ago`;
    const diffDays = Math.floor(diffHours / 24);
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const activeCount = sources.filter((s) => s.is_active).length;
  const healthyCount = sources.filter((s) => s.is_active && s.consecutive_failures === 0 && s.last_success_at).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Crawler Management</h1>
          <p className="text-muted-foreground">
            {activeCount} active sources / {healthyCount} healthy / {sources.length} total
          </p>
        </div>
        <Button variant="outline" onClick={fetchStatus} className="gap-2">
          <Loader2 className="h-4 w-4" />
          Refresh
        </Button>
      </div>

      {/* Sources Table */}
      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b bg-muted/50">
                <tr>
                  <th className="px-4 py-3 text-left font-medium">Source</th>
                  <th className="px-4 py-3 text-left font-medium">Category</th>
                  <th className="px-4 py-3 text-left font-medium">Status</th>
                  <th className="px-4 py-3 text-left font-medium">Reports</th>
                  <th className="px-4 py-3 text-left font-medium">Last Crawl</th>
                  <th className="px-4 py-3 text-left font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {sources.map((source) => (
                  <tr key={source.id} className="hover:bg-muted/30">
                    <td className="px-4 py-3">
                      <div className="font-medium">{source.name}</div>
                      <div className="text-xs text-muted-foreground">{source.slug}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs">
                        {source.category?.replace('_', ' ') || '-'}
                      </span>
                    </td>
                    <td className="px-4 py-3">{getStatusBadge(source)}</td>
                    <td className="px-4 py-3 font-mono">{source.report_count}</td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {formatDate(source.last_crawled_at)}
                    </td>
                    <td className="px-4 py-3">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleTrigger(source.id)}
                        disabled={!source.is_active || triggeringId === source.id}
                        className="gap-1"
                      >
                        {triggeringId === source.id ? (
                          <Loader2 className="h-3 w-3 animate-spin" />
                        ) : (
                          <Play className="h-3 w-3" />
                        )}
                        Run
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
