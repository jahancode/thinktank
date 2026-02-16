'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useAuth } from '@/lib/hooks/useAuth';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Button } from '@/components/ui/button';
import { BookOpen, TrendingUp, Clock, Award, FileText, ArrowLeft } from 'lucide-react';
import { getReports } from '@/lib/api/reports';
import type { ReportListItem } from '@/types/api';

export default function DashboardPage() {
  const { user } = useAuth();
  const [recentReports, setRecentReports] = useState<ReportListItem[]>([]);
  const [reportCount, setReportCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const result = await getReports({ per_page: 5, sort: '-published_at' });
        setRecentReports(result.data);
        setReportCount(result.meta.total);
      } catch {
        // Silently fail - will show zeros
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const stats = [
    {
      title: 'گزارش‌های موجود',
      value: loading ? '...' : String(reportCount),
      icon: FileText,
      description: 'ترجمه شده',
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
    },
    {
      title: 'گزارش‌های خوانده شده',
      value: String(user?.reports_viewed_this_month ?? 0),
      icon: BookOpen,
      description: 'این ماه',
      color: 'text-green-600',
      bgColor: 'bg-green-50',
    },
    {
      title: 'PDF دانلود شده',
      value: String(user?.pdfs_downloaded_this_month ?? 0),
      icon: Clock,
      description: 'این ماه',
      color: 'text-purple-600',
      bgColor: 'bg-purple-50',
    },
    {
      title: 'نوع اشتراک',
      value: user?.subscription_tier === 'pro' ? 'حرفه‌ای' :
             user?.subscription_tier === 'enterprise' ? 'سازمانی' : 'رایگان',
      icon: Award,
      description: user?.subscription_tier === 'free' ? 'ارتقا دهید' : 'فعال',
      color: 'text-orange-600',
      bgColor: 'bg-orange-50',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">
          {user?.full_name ? `سلام ${user.full_name}` : 'خوش آمدید'}
        </h1>
        <p className="mt-2 text-gray-600">به داشبورد پلتفرم هوشمند اندیشکده‌ها خوش آمدید</p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.title}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">{stat.title}</CardTitle>
              <div className={`rounded-lg p-2 ${stat.bgColor}`}>
                <stat.icon className={`h-4 w-4 ${stat.color}`} />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stat.value}</div>
              <p className="text-xs text-muted-foreground">{stat.description}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Recent Reports */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>آخرین گزارش‌ها</CardTitle>
            <CardDescription>تازه‌ترین گزارش‌های ترجمه شده</CardDescription>
          </div>
          <Link href="/dashboard/reports">
            <Button variant="outline" size="sm" className="gap-2">
              مشاهده همه
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-4">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="animate-pulse">
                  <div className="h-4 w-3/4 bg-muted rounded mb-2" />
                  <div className="h-3 w-1/2 bg-muted rounded" />
                </div>
              ))}
            </div>
          ) : recentReports.length > 0 ? (
            <div className="space-y-4">
              {recentReports.map((report) => (
                <Link
                  key={report.id}
                  href={`/dashboard/reports/${report.id}`}
                  className="block hover:bg-muted/50 rounded-lg p-3 -mx-3 transition-colors"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm truncate">
                        {report.title_fa || report.title_en}
                      </p>
                      <p className="text-xs text-muted-foreground truncate mt-1" dir="ltr">
                        {report.title_en}
                      </p>
                    </div>
                    {report.published_at && (
                      <span className="text-xs text-muted-foreground whitespace-nowrap">
                        {new Date(report.published_at).toLocaleDateString('fa-IR')}
                      </span>
                    )}
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground text-center py-4">
              هنوز گزارشی موجود نیست
            </p>
          )}
        </CardContent>
      </Card>

      {/* User Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>اطلاعات حساب کاربری</CardTitle>
          <CardDescription>مشخصات و وضعیت اشتراک شما</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">ایمیل:</span>
            <span className="text-sm text-gray-900">{user?.email}</span>
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">نوع اشتراک:</span>
            <Badge variant={user?.subscription_tier === 'free' ? 'secondary' : 'default'}>
              {user?.subscription_tier === 'free' && 'رایگان'}
              {user?.subscription_tier === 'pro' && 'حرفه‌ای'}
              {user?.subscription_tier === 'enterprise' && 'سازمانی'}
            </Badge>
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">وضعیت:</span>
            <Badge variant={user?.is_verified ? 'default' : 'secondary'}>
              {user?.is_verified ? 'تایید شده' : 'تایید نشده'}
            </Badge>
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">نقش:</span>
            <span className="text-sm text-gray-900">
              {user?.role === 'user' && 'کاربر'}
              {user?.role === 'admin' && 'مدیر'}
              {user?.role === 'super_admin' && 'مدیر ارشد'}
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
