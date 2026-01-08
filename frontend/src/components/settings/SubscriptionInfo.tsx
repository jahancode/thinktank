'use client';

import { CreditCard, Check, Crown, Zap, ExternalLink } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuthStore } from '@/lib/stores/authStore';

// Tier info
const TIER_INFO = {
  free: {
    name: 'رایگان',
    icon: <Zap className="w-5 h-5" />,
    color: 'bg-slate-100 text-slate-800',
    limits: {
      reports_per_month: 10,
      pdfs_per_month: 5,
      alerts: 3,
    },
  },
  pro: {
    name: 'حرفه‌ای',
    icon: <Crown className="w-5 h-5 text-amber-500" />,
    color: 'bg-amber-100 text-amber-800',
    limits: {
      reports_per_month: -1, // Unlimited
      pdfs_per_month: -1,
      alerts: 20,
    },
  },
  enterprise: {
    name: 'سازمانی',
    icon: <Crown className="w-5 h-5 text-purple-500" />,
    color: 'bg-purple-100 text-purple-800',
    limits: {
      reports_per_month: -1,
      pdfs_per_month: -1,
      alerts: -1,
    },
  },
};

// Features by tier
const TIER_FEATURES = {
  free: [
    'دسترسی به ۱۰ گزارش در ماه',
    'دانلود ۵ PDF در ماه',
    '۳ هشدار کلمه کلیدی',
    'خلاصه هفتگی',
  ],
  pro: [
    'دسترسی نامحدود به گزارش‌ها',
    'دانلود نامحدود PDF',
    '۲۰ هشدار کلمه کلیدی',
    'خلاصه روزانه',
    'دسترسی به API',
    'پشتیبانی اولویت‌دار',
  ],
  enterprise: [
    'تمام امکانات پلن حرفه‌ای',
    'هشدارهای نامحدود',
    'بررسی انسانی ترجمه‌ها',
    'گزارش‌های اختصاصی',
    'مدیر حساب اختصاصی',
  ],
};

/**
 * Subscription information and management component.
 */
export function SubscriptionInfo() {
  const { user, isLoading } = useAuthStore();

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
          <Skeleton className="h-4 w-48" />
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </CardContent>
      </Card>
    );
  }

  const tier = user?.subscription_tier || 'free';
  const tierInfo = TIER_INFO[tier];
  const features = TIER_FEATURES[tier];

  // Mock usage data (would come from API in real app)
  const usage = {
    reports_viewed: 7,
    pdfs_downloaded: 3,
    alerts_used: 2,
  };

  const getUsagePercent = (used: number, limit: number) => {
    if (limit === -1) return 0; // Unlimited
    return Math.min(100, (used / limit) * 100);
  };

  return (
    <div className="space-y-6">
      {/* Current Plan */}
      <Card>
        <CardHeader>
          <CardTitle className="font-vazir">پلن فعلی</CardTitle>
          <CardDescription>مشاهده و مدیریت اشتراک</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Plan Info */}
          <div className="flex items-center justify-between p-4 border rounded-lg">
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-lg ${tierInfo.color}`}>
                {tierInfo.icon}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold">پلن {tierInfo.name}</h3>
                  <Badge
                    variant={
                      user?.subscription_status === 'active'
                        ? 'default'
                        : 'secondary'
                    }
                  >
                    {user?.subscription_status === 'active' ? 'فعال' : 'غیرفعال'}
                  </Badge>
                </div>
                <p className="text-sm text-muted-foreground">
                  {tier === 'free'
                    ? 'ارتقا به پلن حرفه‌ای برای دسترسی بیشتر'
                    : 'دسترسی کامل به تمام امکانات'}
                </p>
              </div>
            </div>
            {tier === 'free' && (
              <Button className="gap-2">
                <Crown className="w-4 h-4" />
                ارتقا به حرفه‌ای
              </Button>
            )}
            {tier !== 'free' && (
              <Button variant="outline" className="gap-2">
                <ExternalLink className="w-4 h-4" />
                مدیریت پرداخت
              </Button>
            )}
          </div>

          {/* Usage (for free tier) */}
          {tier === 'free' && (
            <div className="space-y-4">
              <h4 className="font-medium text-sm">مصرف ماهانه</h4>

              {/* Reports */}
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>گزارش‌های خوانده شده</span>
                  <span>
                    {usage.reports_viewed} / {tierInfo.limits.reports_per_month}
                  </span>
                </div>
                <Progress
                  value={getUsagePercent(
                    usage.reports_viewed,
                    tierInfo.limits.reports_per_month
                  )}
                />
              </div>

              {/* PDFs */}
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>PDF های دانلود شده</span>
                  <span>
                    {usage.pdfs_downloaded} / {tierInfo.limits.pdfs_per_month}
                  </span>
                </div>
                <Progress
                  value={getUsagePercent(
                    usage.pdfs_downloaded,
                    tierInfo.limits.pdfs_per_month
                  )}
                />
              </div>

              {/* Alerts */}
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>هشدارهای فعال</span>
                  <span>
                    {usage.alerts_used} / {tierInfo.limits.alerts}
                  </span>
                </div>
                <Progress
                  value={getUsagePercent(usage.alerts_used, tierInfo.limits.alerts)}
                />
              </div>
            </div>
          )}

          {/* Features */}
          <div className="space-y-2">
            <h4 className="font-medium text-sm">امکانات پلن شما</h4>
            <ul className="space-y-2">
              {features.map((feature, i) => (
                <li key={i} className="flex items-center gap-2 text-sm">
                  <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
                  <span>{feature}</span>
                </li>
              ))}
            </ul>
          </div>
        </CardContent>
      </Card>

      {/* Upgrade CTA (for free users) */}
      {tier === 'free' && (
        <Card className="bg-gradient-to-r from-amber-50 to-orange-50 border-amber-200">
          <CardContent className="pt-6">
            <div className="flex flex-col sm:flex-row items-center gap-4">
              <div className="flex-1 text-center sm:text-right">
                <h3 className="font-semibold text-lg mb-1 font-vazir">
                  ارتقا به پلن حرفه‌ای
                </h3>
                <p className="text-sm text-muted-foreground">
                  دسترسی نامحدود به گزارش‌ها، دانلود PDF و API
                </p>
              </div>
              <Button size="lg" className="gap-2">
                <Crown className="w-5 h-5" />
                شروع اشتراک
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
