'use client';
import { useState, useEffect } from 'react';
import Link from 'next/link';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

export function RecoveryForm({ reset = false }: { reset?: boolean }) {
  const [hydrated, setHydrated] = useState(false);
  useEffect(() => setHydrated(true), []);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(''); setMessage('');
    const form = new FormData(event.currentTarget);
    const password = String(form.get('password') || '');
    if (reset && (password !== form.get('confirm') || new TextEncoder().encode(password).length > 72)) {
      setError('رمزها باید یکسان و حداکثر ۷۲ بایت باشند.'); return;
    }
    setBusy(true);
    try {
      if (reset) {
        const token = new URLSearchParams(window.location.search).get('token');
        if (!token) throw new Error('لینک بازیابی نامعتبر است.');
        await apiClient.post('/auth/reset-password', { token, password });
        localStorage.removeItem('access_token'); localStorage.removeItem('refresh_token'); localStorage.removeItem('auth-storage');
        setMessage('رمز عبور تغییر کرد. دوباره وارد شوید.');
      } else {
        await apiClient.post('/auth/forgot-password', { email: form.get('email') });
        setMessage('اگر این ایمیل ثبت شده باشد، لینک بازیابی ارسال می‌شود. پوشه هرزنامه را هم بررسی کنید.');
      }
    } catch (e: any) { setError(e.response?.data?.detail || e.message || 'ارسال درخواست ناموفق بود.'); }
    finally { setBusy(false); }
  }
  return <Card className="w-full max-w-md" dir="rtl">
    <CardHeader><CardTitle>{reset ? 'تعیین رمز عبور جدید' : 'بازیابی رمز عبور'}</CardTitle></CardHeader>
    <CardContent><form method="post" onSubmit={submit} className="space-y-4">
      {!reset ? <div><Label htmlFor="recovery-email">ایمیل</Label><Input id="recovery-email" name="email" type="email" autoComplete="email" required dir="ltr" disabled={busy} /></div> : <>
        <div><Label htmlFor="new-password">رمز عبور جدید</Label><Input id="new-password" name="password" type="password" autoComplete="new-password" minLength={8} required disabled={busy} /></div>
        <div><Label htmlFor="confirm-password">تکرار رمز عبور</Label><Input id="confirm-password" name="confirm" type="password" autoComplete="new-password" minLength={8} required disabled={busy} /></div>
      </>}
      {error && <p role="alert" className="text-destructive text-sm">{error}</p>}
      {message && <p role="status" className="text-green-700 text-sm">{message}</p>}
      <Button disabled={busy || !!message || !hydrated} type="submit" className="w-full">{busy ? 'در حال ارسال…' : reset ? 'ذخیره رمز عبور' : 'ارسال لینک بازیابی'}</Button>
      <Link href="/login" className="block text-center text-primary">بازگشت به ورود</Link>
    </form></CardContent>
  </Card>;
}
