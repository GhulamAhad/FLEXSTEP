import {useState} from 'react';import useLoad from '../hooks/useLoad';import {api} from '../services/api';
export default function Reviews(){
  const [st,setSt]=useState('pending'),[d,reload]=useLoad('/admin/reviews?status='+st);
  return <div><div className="mb-6 flex items-center justify-between"><h1 className="title">Reviews</h1><select className="input !w-auto" aria-label="Show" value={st} onChange={e=>setSt(e.target.value)}><option value="pending">Waiting for approval</option><option value="approved">Approved</option></select></div>
    {d&&!d.length&&<p className="text-neutral-400">{st==='pending'?'No reviews are waiting.':'No approved reviews yet.'}</p>}
    <div className="space-y-3">{(d||[]).map(r=><article key={r.id} className="rounded-md bg-neutral-900 p-4"><p><b>{r.product}</b> by {r.author}, <span className="text-brand">{r.rating}/5</span></p>{r.comment&&<p className="my-1 text-neutral-300">{r.comment}</p>}
      <div className="mt-2 space-x-3">{!r.approved&&<button className="btn !px-4 !py-2" onClick={()=>api(`/admin/reviews/${r.id}/approve`,{method:'PUT'}).then(reload)}>Approve</button>}<button className="btn-ghost !px-4 !py-2" onClick={()=>api('/admin/reviews/'+r.id,{method:'DELETE'}).then(reload)}>Delete</button></div></article>)}</div></div>}
