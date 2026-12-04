import {useState} from 'react';import useLoad from '../hooks/useLoad';import {money} from '../services/api';
export default function Dashboard(){
  const [per,setPer]=useState('daily'),[s]=useLoad('/admin/stats'),[n]=useLoad('/admin/notifications'),[a]=useLoad('/admin/analytics?period='+per);
  if(!s)return <p className="text-neutral-400">Loading…</p>;
  const series=a?.series||[],max=Math.max(1,...series.map(d=>d.revenue)),total=series.reduce((t,d)=>t+d.revenue,0);
  const cards=[['Revenue (delivered)',money(s.revenue)],['Orders',s.orders],['Pending orders',s.pending_orders],['Delivered orders',s.delivered_orders],['Customers',s.customers],['Products',s.products]];
  return <div className="space-y-8"><h1 className="title">Dashboard</h1>
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">{cards.map(([k,v])=><div key={k} className="rounded-md bg-neutral-900 p-5"><p className="text-sm text-neutral-400">{k}</p><p className="mt-1 text-2xl font-black">{v}</p></div>)}</div>
    <section className="rounded-md bg-neutral-900 p-5"><div className="mb-4 flex flex-wrap items-center justify-between gap-2"><h2 className="font-bold">Sales, excluding cancelled: {money(total)}</h2>
      <div className="flex gap-2">{['daily','weekly','monthly'].map(p=><button key={p} onClick={()=>setPer(p)} className={`rounded-md px-3 py-1 capitalize ${per===p?'bg-brand font-bold text-black':'border border-neutral-700'}`}>{p}</button>)}</div></div>
      <div className="flex h-48 items-end gap-1" role="img" aria-label={per+' sales bar chart'}>{series.map(d=><div key={d.label} title={`${d.label}: ${money(d.revenue)}, ${d.orders} orders`} className="flex-1 rounded-t bg-brand" style={{height:`${Math.max(2,d.revenue/max*100)}%`}}/>)}</div>
      <p className="mt-2 text-sm text-neutral-400">{per==='daily'?'Last 30 days':per==='weekly'?'Last 12 weeks':'Last 12 months'}. Hover a bar for details.</p></section>
    <div className="grid gap-6 lg:grid-cols-3">
      <section className="rounded-md bg-neutral-900 p-5"><h2 className="mb-3 font-bold">Best sellers</h2>{a?.top_products?.length?<ul className="space-y-1 text-sm">{a.top_products.map(t=><li key={t.name} className="flex justify-between"><span>{t.name}</span><b>{t.units} sold</b></li>)}</ul>:<p className="text-neutral-400">No sales yet.</p>}</section>
      <section className="rounded-md bg-neutral-900 p-5"><h2 className="mb-3 font-bold">Low stock</h2>{s.low_stock.length?<ul className="space-y-1 text-sm">{s.low_stock.map((l,i)=><li key={i} className="flex justify-between"><span>{l.product}, size {l.size}</span><b className={l.stock===0?'text-red-400':'text-brand'}>{l.stock} left</b></li>)}</ul>:<p className="text-neutral-400">All sizes are well stocked.</p>}</section>
      <section className="rounded-md bg-neutral-900 p-5"><h2 className="mb-3 font-bold">Recent activity</h2><ul className="space-y-1 text-sm">{(n||[]).slice(0,8).map(x=><li key={x.id}><b>{x.title}:</b> {x.message}</li>)}{n?.length===0&&<li className="text-neutral-400">Nothing yet.</li>}</ul></section></div></div>}
