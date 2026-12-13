'use client';
import {useEffect,useState} from 'react';
import {getTasks,moveTask,type Task,type Status} from '@/lib/api';
import {Button} from '@/components/ui/button';
import {Card,CardContent} from '@/components/ui/card';
const statuses:Status[]=['To Do','In Progress','Resolved'];
export default function Home(){
 const [tasks,setTasks]=useState<Task[]>([]);const [error,setError]=useState('');const [loading,setLoading]=useState(true);const [busy,setBusy]=useState(false);
 useEffect(()=>{getTasks().then(setTasks).catch(e=>setError(String(e))).finally(()=>setLoading(false));},[]);
 async function move(id:number,status:Status){setBusy(true);setError('');try{const t=await moveTask(id,status);setTasks(old=>old.map(x=>x.id===id?t:x));}catch(e){setError(String(e));}finally{setBusy(false);}}
 return <main className="mx-auto max-w-6xl p-8"><h1 className="text-4xl font-bold">ReviewPulse</h1><p className="my-4 text-muted-foreground">Local starter · synthetic data · no authentication yet</p>{loading&&<p>Loading…</p>}{error&&<p role="alert">{error} — check FastAPI on port 8000.</p>}<div className="grid gap-4 md:grid-cols-3">{statuses.map(s=><section key={s} className="rounded-xl bg-muted p-4"><h2 className="mb-4 font-semibold">{s}</h2>{tasks.filter(t=>t.status===s).map(t=><Card key={t.id}><CardContent className="space-y-3 pt-4"><h3 className="font-semibold">{t.title}</h3><p>{t.category} · {t.priority}</p><p>{t.description}</p><p>{t.review_ids.length} linked reviews</p>{statuses.filter(x=>x!==s).map(x=><Button key={x} disabled={busy} variant="outline" onClick={()=>move(t.id,x)}>{x}</Button>)}</CardContent></Card>)}</section>)}</div></main>;
}
