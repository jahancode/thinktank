'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { BookOpen, TrendingUp, Clock, Award } from 'lucide-react';

export default function DashboardPage() {
  const { user } = useAuth();

  const stats = [
    {
      title: 'گزارش‌های خوانده شده',
      value: '0',
      icon: BookOpen,
      description: 'این ماه',
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
    },
    {
      title: 'ذخیره‌شده‌ها',
      value: '0',
      icon: Award,
      description: 'مجموع',
      color: 'text-green-600',
      bgColor: 'bg-green-50',
    },
    {
      title: 'زمان مطالعه',
      value: '0',
      icon: Clock,
      description: 'دقیقه',
      color: 'text-purple-600',
      bgColor: 'bg-purple-50',
    },
    {
      title: 'محبوب‌ترین موضوع',
      value: '-',
      icon: TrendingUp,
      description: 'بر اساس علایق شما',
      color: 'text-orange-600',
      bgColor: 'bg-orange-50',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900">
          {user?.full_name ? `سلام ${user.full_name}` : 'خوش آمدید'} 👋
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
              {user?.is_verified ? 'تأیید شده ✓' : 'تأیید نشده'}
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

      {/* Success Message */}
      <Card className="border-green-200 bg-green-50">
        <CardHeader>
          <CardTitle className="text-green-900">🎉 سیستم Layout کامل شد!</CardTitle>
          <CardDescription className="text-green-700">
            مرحله ۴ (Layout Components) با موفقیت تکمیل شد
          </CardDescription>
        </CardHeader>
        <CardContent className="text-green-800">
          <p className="mb-3 font-medium">قابلیت‌های فعال شده:</p>
          <ul className="mr-5 list-disc space-y-2">
            <li>Header با جستجو و نوتیفیکیشن</li>
            <li>Sidebar با منوی کامل</li>
            <li>UserMenu با پروفایل و تنظیمات</li>
            <li>LanguageToggle برای تغییر زبان</li>
            <li>MobileNav برای موبایل</li>
            <li>Dashboard Layout کامل و واکنش‌گرا</li>
          </ul>
          <p className="mt-4 text-sm">
            مراحل بعدی: Reports System (مشاهده و جستجوی گزارش‌ها)
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
