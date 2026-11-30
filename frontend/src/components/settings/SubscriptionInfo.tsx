'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { getAlerts } from '@/lib/api/alerts';

export function SubscriptionInfo() {
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [message,setMessage]=useState('');
  const subscription=useQuery({queryKey:['subscription'],queryFn:async()=> (await apiClient.get<{tier:string;status:string;billing_enabled:boolean;plans:Record<string,boolean>}>('/subscription')).data});
  const usage=useQuery({queryKey:['usage'],queryFn:async()=> (await apiClient.get<{reports_viewed:number;pdfs_downloaded:number;quota_reset_at?:string}>('/users/me/usage')).data});
  const alerts=useQuery({queryKey:['alerts'],queryFn:getAlerts});
  async function action(path:string,tier?:string) {
    if(path==='cancel' && !window.confirm('Cancel at the end of the current billing period?'))return;
    setBusy(true);setError('');setMessage('');
    try {
      const {data}=await apiClient.post<{url?:string;message?:string}>(`/subscription/${path}`,tier?{tier}:undefined);
      if(data.url) window.location.assign(data.url);
      else {setMessage(data.message || 'Saved');await subscription.refetch();}
    } catch(e:any){setError(e.response?.data?.detail || 'Billing request failed. Please retry.');}
    finally{setBusy(false);}
  }
  if(subscription.isPending || usage.isPending)return <p role="status">Loading subscription?</p>;
  if(subscription.isError || usage.isError)return <p role="alert">Unable to load your subscription. <Button onClick={()=>{subscription.refetch();usage.refetch();}}>Retry</Button></p>;
  const plan=subscription.data!;
  return <Card><CardHeader><CardTitle>Subscription and usage</CardTitle></CardHeader><CardContent className="space-y-5">
    <p>Plan: <strong>{plan.tier}</strong> ? Status: {plan.status}</p>
    <dl className="grid gap-3 sm:grid-cols-3">
      <div><dt>Reports this month</dt><dd>{usage.data?.reports_viewed} / {plan.tier==='free'?10:'Unlimited'}</dd></div>
      <div><dt>PDF downloads</dt><dd>{usage.data?.pdfs_downloaded} / {plan.tier==='free'?5:'Unlimited'}</dd></div>
      <div><dt>Saved keyword alerts</dt><dd>{alerts.data?.meta.total ?? '?'}</dd></div>
    </dl>
    {usage.data?.quota_reset_at && <p className="text-sm text-muted-foreground">Reset: {new Date(usage.data.quota_reset_at).toLocaleDateString('fa-IR')}</p>}
    {error && <p role="alert" className="text-destructive">{error}</p>}
    {message && <p role="status">{message}</p>}
    {!plan.billing_enabled ? <p className="text-muted-foreground">Paid subscriptions are not available yet.</p> : <div className="flex flex-wrap gap-3">
      {plan.tier==='free' ? Object.entries(plan.plans).filter(([,enabled])=>enabled).map(([tier])=><Button key={tier} disabled={busy} onClick={()=>action('checkout',tier)}>View {tier} checkout</Button>) : <>
        <Button disabled={busy} onClick={()=>action('portal')}>Manage billing</Button>
        <Button variant="outline" disabled={busy} onClick={()=>action('cancel')}>Cancel subscription</Button>
      </>}
    </div>}
  </CardContent></Card>;
}
