'use client';
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { AdminUser } from '@/lib/api/admin';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
export default function AdminUsersPage(){
  const [page,setPage]=useState(1);
  const [selected,setSelected]=useState<AdminUser|null>(null);
  const [tier,setTier]=useState('free');
  const [reason,setReason]=useState('');
  const cache=useQueryClient();
  const users=useQuery({queryKey:['admin-users',page],queryFn:async()=>(await apiClient.get<{data:AdminUser[];meta:{total_pages:number}}>(`/admin/users?page=${page}`)).data});
  const update=useMutation({mutationFn:async(action:'tier'|'status')=>{
    if(!selected)return;
    const response=action==='tier'?await apiClient.patch<{success:boolean;message?:string}>(`/admin/users/${selected.id}/tier`,undefined,{params:{tier}}):await apiClient.patch<{success:boolean;message?:string}>(`/admin/users/${selected.id}/status`,{is_active:!selected.is_active,reason});
    if(!response.data.success)throw new Error(response.data.message || 'Update failed');
  },onSuccess:()=>{setSelected(null);setReason('');cache.invalidateQueries({queryKey:['admin-users']});}});
  return <div className="space-y-5"><h1 className="text-2xl font-bold">User management</h1>
    {users.isPending && <p role="status">Loading…</p>}{users.isError && <Button onClick={()=>users.refetch()}>Retry</Button>}
    <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr><th>Email</th><th>Role</th><th>Plan</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.data?.data.map(u=><tr key={u.id} className="border-b"><td className="p-3">{u.email}</td><td>{u.role}</td><td>{u.tier}</td><td>{u.is_active?'Active':'Suspended'}</td><td><Button variant="outline" onClick={()=>{setSelected(u);setTier(u.tier);update.reset();}}>Manage</Button></td></tr>)}</tbody></table></div>
    {selected && <section className="border rounded-lg p-5 space-y-3" aria-label="Manage user"><h2>{selected.email}</h2>
      <label className="block">Plan <select value={tier} onChange={e=>setTier(e.target.value)} className="border rounded p-2"><option value="free">Free</option><option value="pro">Pro</option><option value="enterprise">Enterprise</option></select></label>
      <Button disabled={update.isPending} onClick={()=>update.mutate('tier')}>Save plan</Button>
      <Input aria-label="Status change reason" value={reason} onChange={e=>setReason(e.target.value)} placeholder="Reason for status change" maxLength={500}/>
      <Button variant="outline" disabled={update.isPending || reason.trim().length<3} onClick={()=>update.mutate('status')}>{selected.is_active?'Suspend account':'Reactivate account'}</Button>
      <Button variant="ghost" onClick={()=>setSelected(null)}>Close</Button>
      {update.isError && <p role="alert" className="text-destructive">Update failed. Check your permissions and retry.</p>}</section>}
    <div className="flex gap-3"><Button disabled={page===1} onClick={()=>setPage(page-1)}>Previous</Button><Button disabled={!users.data || page>=users.data.meta.total_pages} onClick={()=>setPage(page+1)}>Next</Button></div>
  </div>;
}
