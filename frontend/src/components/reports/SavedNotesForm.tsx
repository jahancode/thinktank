'use client';
import { useState, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ReportListItem } from '@/types/api';
export function SavedNotesForm({report}:{report:ReportListItem}){
  const [open,setOpen]=useState(false);const [folder,setFolder]=useState('default');const [notes,setNotes]=useState('');
  const cache=useQueryClient();
  useEffect(()=>{setFolder(report.saved_folder||'default');setNotes(report.saved_notes||'');},[report]);
  const save=useMutation({mutationFn:()=>apiClient.patch(`/reports/${report.id}/save`,{folder,notes}),onSuccess:()=>cache.invalidateQueries({queryKey:['reports','saved']})});
  return <div className="border rounded-lg p-3"><Button variant="ghost" onClick={()=>setOpen(!open)} aria-expanded={open}>یادداشت و پوشه</Button>
    {open && <form onSubmit={e=>{e.preventDefault();save.mutate();}} className="space-y-3">
      <label htmlFor={`folder-${report.id}`}>پوشه</label><Input id={`folder-${report.id}`} value={folder} onChange={e=>setFolder(e.target.value)} required minLength={1} maxLength={100}/>
      <label htmlFor={`notes-${report.id}`}>یادداشت شخصی</label><textarea id={`notes-${report.id}`} value={notes} onChange={e=>setNotes(e.target.value)} maxLength={20000} className="w-full border rounded p-2 min-h-24"/>
      <Button disabled={save.isPending} type="submit">ذخیره</Button>{save.isSuccess && <p role="status">ذخیره شد.</p>}{save.isError && <p role="alert">ذخیره ناموفق بود.</p>}
    </form>}
  </div>;
}
