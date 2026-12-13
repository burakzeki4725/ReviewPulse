export type Status = 'To Do' | 'In Progress' | 'Resolved';
export type Task = {id:number;title:string;description:string;category:string;priority:string;status:Status;review_ids:number[]};
const base = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
async function request<T>(path:string, init?:RequestInit):Promise<T>{
 const r=await fetch(base+path,init); if(!r.ok) throw new Error(`API error: ${r.status}`); return r.json();
}
export const getTasks=()=>request<Task[]>('/api/projects/1/tasks');
export const moveTask=(id:number,status:Status)=>request<Task>(`/api/projects/1/tasks/${id}/status`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status})});
