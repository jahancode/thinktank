'use client';

import { useState } from 'react';
import { Settings, User, Bell, CreditCard } from 'lucide-react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ProfileForm } from '@/components/settings/ProfileForm';
import { NotificationSettings } from '@/components/settings/NotificationSettings';
import { InterestsForm } from '@/components/settings/InterestsForm';
import { SubscriptionInfo } from '@/components/settings/SubscriptionInfo';

/**
 * Settings page with tabs for profile, notifications, and subscription.
 */
export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState('profile');

  return (
    <div className="space-y-6" dir="rtl">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold font-vazir flex items-center gap-2">
          <Settings className="w-6 h-6" />
          تنظیمات
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          مدیریت حساب کاربری و تنظیمات
        </p>
      </div>

      {/* Settings Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="profile" className="gap-2 font-vazir">
            <User className="w-4 h-4" />
            پروفایل
          </TabsTrigger>
          <TabsTrigger value="notifications" className="gap-2 font-vazir">
            <Bell className="w-4 h-4" />
            اعلان‌ها
          </TabsTrigger>
          <TabsTrigger value="subscription" className="gap-2 font-vazir">
            <CreditCard className="w-4 h-4" />
            اشتراک
          </TabsTrigger>
        </TabsList>

        <TabsContent value="profile" className="mt-6">
          <ProfileForm />
          <InterestsForm />
        </TabsContent>

        <TabsContent value="notifications" className="mt-6">
          <NotificationSettings />
        </TabsContent>

        <TabsContent value="subscription" className="mt-6">
          <SubscriptionInfo />
        </TabsContent>
      </Tabs>
    </div>
  );
}
