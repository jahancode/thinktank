'use client';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
import Link from 'next/link';
import { useState } from 'react';
interface Notice { id:string; title:string; body?:string; report_id?:string; is_read:boolean }
export default function NotificationsPage(){
  const [page,setPage]=useState(1);
  const cache=useQueryClient();
  const notices=useQuery({queryKey:['notifications',page],queryFn:async()=>(await apiClient.get<{data:Notice[];meta:{total_pages:number}}>(`/notifications?page=${page}`)).data});
  const read=useMutation({mutationFn:(id:string)=>apiClient.patch(`/notifications/${id}/read`),onSuccess:()=>cache.invalidateQueries({queryKey:['notifications']})});
  const all=useMutation({mutationFn:()=>apiClient.post('/notifications/read-all'),onSuccess:()=>cache.invalidateQueries({queryKey:['notifications']})});
  return <div className="space-y-5" dir="rtl"><h1 className="text-2xl font-bold">اعلان‌ها</h1>
    <Button onClick={()=>all.mutate()} disabled={all.isPending}>خواندن همه</Button>
    {(notices.isError || read.isError || all.isError) && <p role="alert">درخواست ناموفق بود. <Button onClick={()=>notices.refetch()}>تلاش مجدد</Button></p>}
    {notices.isPending && <p role="status">در حال بارگذاری…</p>}
    {notices.data?.data.length===0 && <p>اعلانی ندارید.</p>}
    {notices.data?.data.map(n=><article key={n.id} className={`rounded-lg border p-4 space-y-2 ${n.is_read?'':'bg-blue-50'}`}><h2 className="font-semibold">{n.title}</h2><p>{n.body}</p>
      {n.report_id && <Link className="text-primary" href={`/dashboard/reports/${n.report_id}`}>مشاهده گزارش</Link>}
      {!n.is_read && <Button variant="outline" disabled={read.isPending} onClick={()=>read.mutate(n.id)}>خواندم</Button>}</article>)}
    <div className="flex gap-3"><Button disabled={page===1} onClick={()=>setPage(page-1)}>قبلی</Button><Button disabled={!notices.data || page>=notices.data.meta.total_pages} onClick={()=>setPage(page+1)}>بعدی</Button></div>
  </div>;
}
