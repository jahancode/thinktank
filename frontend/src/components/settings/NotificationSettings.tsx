'use client';

import { useState, useEffect } from 'react';
import { Bell, Mail, MessageCircle, Save } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuthStore } from '@/lib/stores/authStore';
import { toast } from 'sonner';

/**
 * Notification preferences component.
 */
export function NotificationSettings() {
  const { user, isLoading } = useAuthStore();

  // Notification settings state
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [telegramEnabled, setTelegramEnabled] = useState(false);
  const [digestFrequency, setDigestFrequency] = useState<string>('daily');
  const [alertNotifications, setAlertNotifications] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  // Initialize from user preferences
  useEffect(() => {
    if (user) {
      setDigestFrequency(user.digest_frequency || 'daily');
    }
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);

    try {
      // TODO: Implement notification settings update API call
      await new Promise((resolve) => setTimeout(resolve, 1000)); // Simulate API call
      toast.success('تنظیمات ذخیره شد', { description: 'تنظیمات اعلان‌ها با موفقیت بروزرسانی شد' });
    } catch (error) {
      toast.error('خطا', { description: 'ذخیره تنظیمات با مشکل مواجه شد' });
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
          <Skeleton className="h-4 w-48" />
        </CardHeader>
        <CardContent className="space-y-4">
          {[...Array(4)].map((_, i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-vazir">تنظیمات اعلان‌ها</CardTitle>
        <CardDescription>
          نحوه دریافت اعلان‌ها و خلاصه‌های روزانه را تنظیم کنید
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Notification Channels */}
          <div className="space-y-4">
            <h4 className="font-medium text-sm">کانال‌های اعلان</h4>

            {/* Email */}
            <div className="flex items-center justify-between p-4 border rounded-lg">
              <div className="flex items-center gap-3">
                <Mail className="h-5 w-5 text-muted-foreground" />
                <div>
                  <Label htmlFor="email-enabled" className="font-medium">
                    ایمیل
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    دریافت اعلان‌ها و خلاصه‌ها از طریق ایمیل
                  </p>
                </div>
              </div>
              <Switch
                id="email-enabled"
                checked={emailEnabled}
                onCheckedChange={setEmailEnabled}
              />
            </div>

            {/* Telegram */}
            <div className="flex items-center justify-between p-4 border rounded-lg">
              <div className="flex items-center gap-3">
                <MessageCircle className="h-5 w-5 text-muted-foreground" />
                <div>
                  <Label htmlFor="telegram-enabled" className="font-medium">
                    تلگرام
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    دریافت اعلان‌ها در ربات تلگرام
                  </p>
                </div>
              </div>
              <Switch
                id="telegram-enabled"
                checked={telegramEnabled}
                onCheckedChange={setTelegramEnabled}
              />
            </div>
          </div>

          {/* Digest Frequency */}
          <div className="space-y-4">
            <h4 className="font-medium text-sm">تناوب خلاصه گزارش‌ها</h4>
            <RadioGroup
              value={digestFrequency}
              onValueChange={setDigestFrequency}
              className="space-y-2"
            >
              <div className="flex items-center space-x-2 space-x-reverse p-3 border rounded-lg">
                <RadioGroupItem value="realtime" id="realtime" />
                <Label htmlFor="realtime" className="flex-1 cursor-pointer">
                  <span className="font-medium">لحظه‌ای</span>
                  <p className="text-sm text-muted-foreground">
                    بلافاصله پس از انتشار هر گزارش جدید
                  </p>
                </Label>
              </div>
              <div className="flex items-center space-x-2 space-x-reverse p-3 border rounded-lg">
                <RadioGroupItem value="daily" id="daily" />
                <Label htmlFor="daily" className="flex-1 cursor-pointer">
                  <span className="font-medium">روزانه</span>
                  <p className="text-sm text-muted-foreground">
                    یک خلاصه روزانه از گزارش‌های جدید (ساعت ۸ صبح)
                  </p>
                </Label>
              </div>
              <div className="flex items-center space-x-2 space-x-reverse p-3 border rounded-lg">
                <RadioGroupItem value="weekly" id="weekly" />
                <Label htmlFor="weekly" className="flex-1 cursor-pointer">
                  <span className="font-medium">هفتگی</span>
                  <p className="text-sm text-muted-foreground">
                    یک خلاصه هفتگی از بهترین گزارش‌ها (شنبه‌ها)
                  </p>
                </Label>
              </div>
              <div className="flex items-center space-x-2 space-x-reverse p-3 border rounded-lg">
                <RadioGroupItem value="none" id="none" />
                <Label htmlFor="none" className="flex-1 cursor-pointer">
                  <span className="font-medium">غیرفعال</span>
                  <p className="text-sm text-muted-foreground">
                    خلاصه‌ها ارسال نشود
                  </p>
                </Label>
              </div>
            </RadioGroup>
          </div>

          {/* Alert Notifications */}
          <div className="flex items-center justify-between p-4 border rounded-lg">
            <div className="flex items-center gap-3">
              <Bell className="h-5 w-5 text-muted-foreground" />
              <div>
                <Label htmlFor="alerts-enabled" className="font-medium">
                  هشدارهای کلمه کلیدی
                </Label>
                <p className="text-sm text-muted-foreground">
                  دریافت اعلان وقتی گزارشی با کلمات کلیدی شما منتشر شد
                </p>
              </div>
            </div>
            <Switch
              id="alerts-enabled"
              checked={alertNotifications}
              onCheckedChange={setAlertNotifications}
            />
          </div>

          {/* Submit Button */}
          <Button type="submit" disabled={isSaving} className="gap-2">
            <Save className="h-4 w-4" />
            {isSaving ? 'در حال ذخیره...' : 'ذخیره تنظیمات'}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
