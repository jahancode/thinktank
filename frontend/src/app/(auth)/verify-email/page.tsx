'use client';
import { useState } from 'react';
import Link from 'next/link';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
export default function VerifyEmailPage() {
  const [message,setMessage]=useState('');
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  async function verify() {
    setBusy(true);setError('');
    try {
      const token=new URLSearchParams(window.location.search).get('token');
      if(!token)throw new Error('Invalid verification link');
      await apiClient.post('/auth/verify-email',{token});
      setMessage('ایمیل شما تأیید شد.');
    }catch(e:any){setError(e.response?.data?.detail || e.message);}
    finally{setBusy(false);}
  }
  return <div className="space-y-4" dir="rtl"><h1 className="text-2xl font-bold">تأیید ایمیل</h1>
    {message && <p role="status">{message}</p>}{error && <p role="alert" className="text-destructive">{error}</p>}
    <Button onClick={verify} disabled={busy || !!message}>{busy?'در حال تأیید…':'تأیید آدرس ایمیل'}</Button>
    <Link href="/dashboard/settings" className="block">بازگشت به تنظیمات</Link></div>;
}
