'use client';
import { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { getCrawlerStatus } from '@/lib/api/admin';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
export default function AdminSourcesPage(){
  const [id,setId]=useState('');const [enabled,setEnabled]=useState(true);const [delay,setDelay]=useState(2);const [pages,setPages]=useState(3);const [reset,setReset]=useState(false);
  const cache=useQueryClient();
  const sources=useQuery({queryKey:['crawler-status'],queryFn:getCrawlerStatus});
  const source=useQuery({queryKey:['source-controls',id],enabled:!!id,queryFn:async()=>(await apiClient.get<{name:string;is_active:boolean;consecutive_failures:number;crawler_config:{delay_seconds?:number;pagination?:{max_pages?:number}}}>(`/admin/sources/${id}`)).data});
  useEffect(()=>{if(source.data){setEnabled(source.data.is_active);setDelay(source.data.crawler_config.delay_seconds||2);setPages(source.data.crawler_config.pagination?.max_pages||3);setReset(false);}},[source.data]);
  const save=useMutation({mutationFn:()=>apiClient.patch(`/admin/sources/${id}`,{is_active:enabled,delay_seconds:delay,max_pages:pages,reset_failures:reset}),onSuccess:()=>{cache.invalidateQueries({queryKey:['source-controls',id]});cache.invalidateQueries({queryKey:['crawler-status']});}});
  return <div className="space-y-5"><h1 className="text-2xl font-bold">Source controls</h1>
    <label className="block">Source <select className="border rounded p-2" value={id} onChange={e=>{setId(e.target.value);save.reset();}}><option value="">Choose a source</option>{sources.data?.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
    {(sources.isError || source.isError) && <p role="alert">Unable to load sources. <Button onClick={()=>{sources.refetch();source.refetch();}}>Retry</Button></p>}
    {source.data && <form className="border rounded-lg p-5 space-y-4 max-w-lg" onSubmit={e=>{e.preventDefault();save.mutate();}}>
      <h2>{source.data.name}</h2><label className="flex gap-2"><input type="checkbox" checked={enabled} onChange={e=>setEnabled(e.target.checked)}/>Enable scheduled crawling</label>
      <label className="block">Delay between requests (seconds)<Input type="number" min={0.5} max={60} step={0.5} required value={delay} onChange={e=>setDelay(Number(e.target.value))}/></label>
      <label className="block">Maximum pages<Input type="number" min={1} max={10} required value={pages} onChange={e=>setPages(Number(e.target.value))}/></label>
      <p>Consecutive failures: {source.data.consecutive_failures}</p><label className="flex gap-2"><input type="checkbox" checked={reset} onChange={e=>setReset(e.target.checked)}/>Reset circuit breaker after investigating failures</label>
      <Button disabled={save.isPending} type="submit">{save.isPending?'Saving…':'Save source settings'}</Button>
      {save.isSuccess && <p role="status">Source settings saved.</p>}{save.isError && <p role="alert">Unable to save source settings.</p>}
    </form>}
  </div>;
}
