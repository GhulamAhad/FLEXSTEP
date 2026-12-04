import {useState} from 'react';import useLoad from '../hooks/useLoad';import {api,money} from '../services/api';
const NEXT={pending:['confirmed','cancelled'],confirmed:['processing','cancelled'],processing:['shipped','cancelled'],shipped:['delivered'],delivered:[],cancelled:[]};
export default function Orders(){
  const [st,setSt]=useState(''),[data,reload]=useLoad('/admin/orders?page_size=50'+(st?'&status='+st:'')),[track,setTrack]=useState({}),[err,setErr]=useState('');
  const move=(o,status)=>api(`/admin/orders/${o.id}/status`,{method:'PUT',body:{status,tracking_number:track[o.id]||null}}).then(()=>{setErr('');reload()}).catch(e=>setErr(e.message));
  return <div><div className="mb-6 flex items-center justify-between"><h1 className="title">Orders</h1><select className="input !w-auto" aria-label="Filter by status" value={st} onChange={e=>setSt(e.target.value)}><option value="">All statuses</option>{Object.keys(NEXT).map(s=><option key={s}>{s}</option>)}</select></div>
    {err&&<p className="mb-3 text-red-400" role="alert">{err}</p>}{data&&!data.items?.length&&<p className="text-neutral-400">No orders here yet.</p>}
    <div className="space-y-4">{data?.items?.map(o=><article key={o.id} className="rounded-md bg-neutral-900 p-5">
      <div className="flex flex-wrap justify-between gap-2"><h2 className="font-bold">Order #{o.id}, {money(o.total)}</h2><span className="font-semibold capitalize text-brand">{o.status}</span></div>
      <p className="text-sm text-neutral-400">{o.ship_name}, {o.ship_phone}, {o.ship_address}, {o.ship_city}</p><p className="text-sm text-neutral-400">Payment: {o.payment?.method} ({o.payment?.status}){o.discount>0&&`, discount ${money(o.discount)}`}</p>
      <ul className="my-2 text-sm">{o.items.map((i,k)=><li key={k}>{i.product_name} ({i.size}, {i.color}) × {i.quantity}</li>)}</ul>
      <div className="flex flex-wrap items-center gap-2">{o.status==='processing'&&<input className="input !w-48 !py-2" placeholder="Tracking number" value={track[o.id]||''} onChange={e=>setTrack({...track,[o.id]:e.target.value})}/>}
        {NEXT[o.status].map(s=><button key={s} className={s==='cancelled'?'btn-ghost !py-2':'btn !py-2'} onClick={()=>move(o,s)}>{s==='cancelled'?'Cancel order':'Mark '+s}</button>)}</div></article>)}</div></div>}
