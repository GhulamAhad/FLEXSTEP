import {useEffect,useState} from 'react';import {api} from '../services/api';import {useAuth} from '../context/AuthContext';
const stars=n=>'★'.repeat(n)+'☆'.repeat(5-n);
export default function Reviews({productId}){
  const {user}=useAuth(),[d,setD]=useState({average:0,count:0,items:[]}),[r,setR]=useState(5),[c,setC]=useState(''),[msg,setMsg]=useState('');
  useEffect(()=>{api(`/products/${productId}/reviews`).then(setD).catch(()=>{})},[productId]);
  const submit=e=>{e.preventDefault();api(`/products/${productId}/reviews`,{method:'POST',body:{rating:+r,comment:c||null}}).then(x=>{setMsg(x.message);setC('')}).catch(x=>setMsg(x.message))};
  return <section className="mt-16 max-w-3xl"><h2 className="title mb-2">Reviews</h2>
    <p className="mb-4 text-neutral-400">{d.count?<><span className="text-brand">{stars(Math.round(d.average))}</span> {d.average} from {d.count} {d.count===1?'review':'reviews'}</>:'No reviews yet.'}</p>
    <ul className="space-y-4">{d.items.map(i=><li key={i.id} className="border-b border-neutral-800 pb-3"><p><span className="text-brand">{stars(i.rating)}</span> <b className="ml-2">{i.author}</b></p>{i.comment&&<p className="text-neutral-300">{i.comment}</p>}</li>)}</ul>
    {user&&<form onSubmit={submit} className="mt-6 space-y-3"><h3 className="font-bold">Bought this? Rate it</h3>
      <select className="input !w-auto" aria-label="Rating" value={r} onChange={e=>setR(e.target.value)}>{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} {n===1?'star':'stars'}</option>)}</select>
      <textarea className="input" rows="3" maxLength="1000" placeholder="How do they fit and feel?" value={c} onChange={e=>setC(e.target.value)}/><button className="btn">Submit review</button>{msg&&<p className="text-brand" role="status">{msg}</p>}</form>}</section>}
