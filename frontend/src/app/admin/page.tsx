'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Users,
  FileText,
  Globe,
  DollarSign,
  Clock,
  AlertTriangle,
  CheckCircle,
  Loader2,
} from 'lucide-react';
import { getDashboardStats, getAiCosts } from '@/lib/api/admin';
import type { DashboardStats, AiCosts } from '@/lib/api/admin';

export default function AdminDashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [costs, setCosts] = useState<AiCosts | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [statsData, costsData] = await Promise.all([
          getDashboardStats(),
          getAiCosts('month'),
        ]);
        setStats(statsData);
        setCosts(costsData);
      } catch (error) {
        console.error('Failed to fetch admin stats:', error);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Admin Dashboard</h1>
        <p className="text-muted-foreground">Platform overview and quick actions</p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.users.total ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              {stats?.users.active_today ?? 0} active today / {stats?.users.pro_subscribers ?? 0} pro
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Reports</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.reports.total ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              <span className="text-green-600">{stats?.reports.translated ?? 0} translated</span>
              {' / '}
              <span className="text-yellow-600">{stats?.reports.pending ?? 0} pending</span>
              {' / '}
              <span className="text-red-600">{stats?.reports.failed ?? 0} failed</span>
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Active Sources</CardTitle>
            <Globe className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.active_sources ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              <Link href="/admin/crawlers" className="text-primary hover:underline">
                Manage crawlers &rarr;
              </Link>
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">AI Cost (Month)</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              ${costs?.total_cost_usd?.toFixed(2) ?? '0.00'}
            </div>
            <p className="text-xs text-muted-foreground">
              {costs?.total_translations ?? 0} translations
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Report Status Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Report Pipeline</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
            {[
              { label: 'Translated', value: stats?.reports.translated ?? 0, icon: CheckCircle, color: 'text-green-600' },
              { label: 'Pending', value: stats?.reports.pending ?? 0, icon: Clock, color: 'text-yellow-600' },
              { label: 'Processing', value: stats?.reports.processing ?? 0, icon: Loader2, color: 'text-blue-600' },
              { label: 'Failed', value: stats?.reports.failed ?? 0, icon: AlertTriangle, color: 'text-red-600' },
              { label: 'Total', value: stats?.reports.total ?? 0, icon: FileText, color: 'text-gray-600' },
            ].map((item) => (
              <div key={item.label} className="text-center">
                <item.icon className={`h-5 w-5 mx-auto mb-1 ${item.color}`} />
                <div className="text-xl font-bold">{item.value}</div>
                <div className="text-xs text-muted-foreground">{item.label}</div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* AI Cost by Model */}
      {costs && Object.keys(costs.by_model).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>AI Cost by Model</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(costs.by_model).map(([model, data]) => (
                <div key={model} className="flex items-center justify-between">
                  <div>
                    <span className="font-medium text-sm">{model}</span>
                    <span className="text-xs text-muted-foreground ml-2">
                      ({data.translations} translations)
                    </span>
                  </div>
                  <span className="font-mono text-sm">${data.cost.toFixed(4)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Link href="/admin/crawlers">
            <Button variant="outline" className="gap-2">
              <Globe className="h-4 w-4" />
              Manage Crawlers
            </Button>
          </Link>
          <Link href="/api/docs" target="_blank">
            <Button variant="outline" className="gap-2">
              <FileText className="h-4 w-4" />
              API Docs
            </Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
