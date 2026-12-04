import {useEffect,useState} from 'react';import {Link,useSearchParams} from 'react-router-dom';import {api,money} from '../services/api';import {useAuth} from '../context/AuthContext';import usePageTitle from '../hooks/usePageTitle';
export default function Account(){
  usePageTitle('My account');const {user,logout}=useAuth(),[sp]=useSearchParams(),[orders,setOrders]=useState(null),[err,setErr]=useState('');
  const load=()=>api('/orders').then(setOrders).catch(e=>setErr(e.message));useEffect(()=>{load()},[]);
  const cancel=id=>api(`/orders/${id}/cancel`,{method:'POST'}).then(load).catch(e=>setErr(e.message));
  return <div className="mx-auto max-w-4xl px-4 py-8"><div className="flex items-center justify-between"><div><h1 className="title">{user.full_name}</h1><p className="text-neutral-400">{user.email}</p></div><div className="flex gap-3"><Link to="/account/settings" className="btn-ghost">Profile and addresses</Link><button className="btn-ghost" onClick={logout}>Log out</button></div></div>
    {sp.get('placed')&&<p className="mt-6 rounded-md border border-brand p-4 font-semibold" role="status">Order #{sp.get('placed')} is placed. Pay the courier when it arrives.</p>}
    <h2 className="mb-4 mt-10 text-2xl font-bold">Your orders</h2>{err&&<p className="text-red-400">{err}</p>}{orders&&!orders.length&&<p className="text-neutral-400">No orders yet.</p>}
    <div className="space-y-4">{orders?.map(o=><article key={o.id} className="rounded-md bg-neutral-900 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-bold">Order #{o.id}</h3><span className="rounded bg-neutral-800 px-3 py-1 text-sm font-semibold capitalize text-brand">{o.status}</span></div>
      <p className="text-sm text-neutral-400">{new Date(o.created_at).toLocaleDateString()} · {o.payment?.method==='cod'?'Cash on delivery':o.payment?.method} ({o.payment?.status}){o.tracking_number&&` · Tracking ${o.tracking_number}`}</p>
      <ul className="my-3 text-sm">{o.items.map((i,k)=><li key={k}>{i.product_name} ({i.size}, {i.color}) × {i.quantity}</li>)}</ul>
      <div className="flex items-center justify-between"><b>{money(o.total)}</b>{o.status==='pending'&&<button className="text-sm underline hover:text-brand" onClick={()=>cancel(o.id)}>Cancel order</button>}</div></article>)}</div></div>}
