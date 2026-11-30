'use client';
import { useQuery } from '@tanstack/react-query';
import { useState, useEffect } from 'react';
import { getTags } from '@/lib/api/tags';
import { apiClient } from '@/lib/api/client';
import { useAuthStore } from '@/lib/stores/authStore';
import { Button } from '@/components/ui/button';
export function InterestsForm(){
  const user=useAuthStore(s=>s.user);
  const [selected,setSelected]=useState<string[]>([]);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState('');
  const tags=useQuery({queryKey:['tags'],queryFn:()=>getTags()});
  useEffect(()=>{setSelected(user?.user_interests || []);},[user]);
  async function submit(event:React.FormEvent){
    event.preventDefault();setBusy(true);setMessage('');
    try {
      await apiClient.put('/users/me/interests',selected);
      if(user)useAuthStore.getState().setUser({...user,user_interests:selected});
      setMessage('علاقه‌مندی‌ها ذخیره شد.');
    } catch(e:any){setMessage(e.response?.data?.detail || 'ذخیره ناموفق بود.');}
    finally{setBusy(false);}
  }
  return <form onSubmit={submit} className="space-y-3 border rounded-lg p-5"><h2 className="font-semibold">موضوعات مورد علاقه</h2>
    <p className="text-sm text-muted-foreground">حداکثر ۲۰ موضوع برای پیشنهاد گزارش انتخاب کنید.</p>
    {tags.isError && <Button type="button" onClick={()=>tags.refetch()}>تلاش مجدد</Button>}
    {tags.isPending && <p role="status">در حال بارگذاری…</p>}
    <div className="flex flex-wrap gap-3">{tags.data?.data.map(t=><label key={t.id} className="flex gap-2 items-center"><input type="checkbox" checked={selected.includes(t.slug)} disabled={busy || (!selected.includes(t.slug) && selected.length>=20)} onChange={e=>setSelected(e.target.checked?[...selected,t.slug]:selected.filter(x=>x!==t.slug))} />{t.name_fa || t.name_en}</label>)}</div>
    <p role="status">{message}</p><Button type="submit" disabled={busy || tags.isPending || tags.isError}>{busy?'در حال ذخیره…':'ذخیره علاقه‌مندی‌ها'}</Button>
  </form>;
}
