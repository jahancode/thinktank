'use client';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
interface Spending { enabled:boolean; hard_limit_usd:number; max_call_usd:number; month_committed_usd:number; remaining_usd:number; calls:{id:string;model:string;reserved_usd:number;charged_usd:number|null;status:string;created_at:string}[] }
export default function SpendingPage(){
  const query=useQuery({queryKey:['admin-spending'],queryFn:async()=>(await apiClient.get<Spending>('/admin/spending')).data});
  if(query.isPending)return <p role="status">Loading spending controls…</p>;
  if(query.isError)return <p role="alert">Unable to load spending. <Button onClick={()=>query.refetch()}>Retry</Button></p>;
  const data=query.data;
  return <div className="space-y-5"><h1 className="text-2xl font-bold">AI spending</h1><p>Processing: <strong>{data.enabled?'Enabled':'Disabled'}</strong></p>
    <dl className="grid gap-4 sm:grid-cols-4">{[['Monthly cap',data.hard_limit_usd],['Per-call cap',data.max_call_usd],['Charged + reserved',data.month_committed_usd],['Remaining',data.remaining_usd]].map(([label,value])=><div className="rounded border p-4" key={label}><dt>{label}</dt><dd className="text-xl font-semibold">${Number(value).toFixed(4)}</dd></div>)}</dl>
    <p className="text-sm text-muted-foreground">Uncertain provider calls retain their reservation. Review provider billing before reconciling them. Caps are controlled by deployment settings; model prices are managed in Models.</p>
    <Button variant="outline" onClick={()=>query.refetch()} disabled={query.isRefetching}>Refresh</Button>
    <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr><th>Model</th><th>Reserved USD</th><th>Charged USD</th><th>Status</th><th>Time</th></tr></thead><tbody>{data.calls.map(c=><tr key={c.id} className="border-b"><td className="p-3">{c.model}</td><td>{c.reserved_usd.toFixed(6)}</td><td>{c.charged_usd?.toFixed(6) ?? 'Unconfirmed'}</td><td>{c.status}</td><td>{new Date(c.created_at).toLocaleString()}</td></tr>)}</tbody></table></div>
    {data.calls.length===0 && <p>No provider calls recorded this month.</p>}
  </div>;
}
