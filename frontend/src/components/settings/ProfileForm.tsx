'use client';

import { useState, useEffect } from 'react';
import { User, Mail, Save } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuthStore } from '@/lib/stores/authStore';
import { toast } from 'sonner';
import { updateProfile } from '@/lib/api/users';
import { apiClient } from '@/lib/api/client';

/**
 * Profile settings form component.
 */
export function ProfileForm() {
  const { user, isLoading } = useAuthStore();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  // Initialize form with user data
  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      setEmail(user.email);
    }
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);

    try {
      const updated = await updateProfile({ full_name: fullName });
      useAuthStore.getState().setUser(updated);
      toast.success('پروفایل بروزرسانی شد', { description: 'تغییرات با موفقیت ذخیره شد' });
    } catch (error) {
      toast.error('خطا', { description: 'بروزرسانی پروفایل با مشکل مواجه شد' });
    } finally {
      setIsSaving(false);
    }
  };

  // Get initials for avatar
  const getInitials = (name: string | undefined | null) => {
    if (!name) return user?.email?.[0]?.toUpperCase() || 'U';
    return name
      .split(' ')
      .map((n) => n[0])
      .join('')
      .toUpperCase()
      .slice(0, 2);
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
          <Skeleton className="h-4 w-48" />
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-20 w-20 rounded-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-24" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-vazir">اطلاعات پروفایل</CardTitle>
        <CardDescription>اطلاعات حساب کاربری خود را مدیریت کنید</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Avatar */}
          <div className="flex items-center gap-4">
            <Avatar className="h-20 w-20">
              <AvatarImage src={user?.avatar_url || undefined} />
              <AvatarFallback className="text-lg">
                {getInitials(user?.full_name)}
              </AvatarFallback>
            </Avatar>
            <div>
              <p className="font-medium">{user?.full_name || 'کاربر'}</p>
              <p className="text-sm text-muted-foreground">{user?.email}</p>
            </div>
          </div>

          {!user?.is_verified && <div className="space-y-2 border rounded p-3"><p>???? ?????? ????? ??????? ???? ????? ??? ?? ????? ????.</p><Button type="button" variant="outline" onClick={async()=>{try{await apiClient.post('/auth/verification');toast.success('????? ????? ????? ??');}catch{toast.error('????? ????? ????? ?????? ???');}}}>????? ?????</Button></div>}
          {/* Full Name */}
          <div className="space-y-2">
            <Label htmlFor="fullName">نام کامل</Label>
            <div className="relative">
              <User className="absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                id="fullName"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="نام و نام خانوادگی"
                className="pr-10 font-vazir"
              />
            </div>
          </div>

          {/* Email (read-only for now) */}
          <div className="space-y-2">
            <Label htmlFor="email">ایمیل</Label>
            <div className="relative">
              <Mail className="absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                id="email"
                type="email"
                value={email}
                readOnly
                disabled
                className="pr-10"
                dir="ltr"
              />
            </div>
            <p className="text-xs text-muted-foreground">
              برای تغییر ایمیل با پشتیبانی تماس بگیرید
            </p>
          </div>

          {/* Account Info */}
          <div className="rounded-lg bg-muted p-4 space-y-2">
            <h4 className="font-medium text-sm">اطلاعات حساب</h4>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <span className="text-muted-foreground">وضعیت حساب:</span>
              <span className={user?.is_verified ? 'text-green-600' : 'text-yellow-600'}>
                {user?.is_verified ? 'تایید شده' : 'تایید نشده'}
              </span>
              <span className="text-muted-foreground">نقش:</span>
              <span>
                {user?.role === 'admin' ? 'مدیر' : user?.role === 'super_admin' ? 'مدیر ارشد' : 'کاربر'}
              </span>
              <span className="text-muted-foreground">تاریخ عضویت:</span>
              <span>
                {user?.created_at
                  ? new Date(user.created_at).toLocaleDateString('fa-IR')
                  : '-'}
              </span>
            </div>
          </div>

          {/* Submit Button */}
          <Button type="submit" disabled={isSaving} className="gap-2">
            <Save className="h-4 w-4" />
            {isSaving ? 'در حال ذخیره...' : 'ذخیره تغییرات'}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
