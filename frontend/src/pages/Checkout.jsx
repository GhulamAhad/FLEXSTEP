import {useEffect,useState} from 'react';import {Link,useNavigate} from 'react-router-dom';import {api,money} from '../services/api';import {useAuth} from '../context/AuthContext';import {useCart} from '../context/CartContext';import usePageTitle from '../hooks/usePageTitle';
export default function Checkout(){
  usePageTitle('Checkout');const {user}=useAuth(),{cart,reload}=useCart(),nav=useNavigate();
  const [f,setF]=useState({ship_name:user?.full_name||'',ship_phone:user?.phone||'',ship_address:'',ship_city:''}),[code,setCode]=useState(''),[disc,setDisc]=useState(0),[cm,setCm]=useState(''),[err,setErr]=useState(''),[busy,setBusy]=useState(false),[rule,setRule]=useState({flat:0,free_over:0}),[addrs,setAddrs]=useState([]);
  const use=d=>setF(p=>({...p,ship_name:d.full_name,ship_phone:d.phone,ship_address:d.address_line,ship_city:d.city}));
  useEffect(()=>{api('/shipping').then(setRule).catch(()=>{})},[]);
  useEffect(()=>{api('/addresses').then(a=>{setAddrs(a);const d=a.find(x=>x.is_default);if(d)use(d)}).catch(()=>{})},[]);
  if(!cart.items.length)return <div className="p-16 text-center"><h1 className="title">Nothing to check out</h1><Link to="/shop" className="btn mt-6">Find your pair</Link></div>;
  const ship=cart.subtotal>=rule.free_over?0:rule.flat,total=cart.subtotal-disc+ship,on=k=>e=>setF({...f,[k]:e.target.value});
  const apply=()=>api('/coupons/validate',{method:'POST',body:{code}}).then(r=>{setDisc(r.discount);setCm('Coupon applied')}).catch(e=>{setDisc(0);setCm(e.message)});
  const submit=async e=>{e.preventDefault();setBusy(true);setErr('');
    try{const o=await api('/orders',{method:'POST',body:{...f,payment_method:'cod',coupon_code:disc?code:null}});await reload();nav('/account?placed='+o.id)}catch(x){setErr(x.message);setBusy(false)}};
  return <form onSubmit={submit} className="mx-auto grid max-w-5xl gap-8 px-4 py-8 md:grid-cols-[1fr_340px]">
    <div className="space-y-4"><h1 className="title">Delivery details</h1>{addrs.length>0&&<select className="input" aria-label="Saved addresses" defaultValue="" onChange={e=>{const d=addrs.find(x=>x.id===+e.target.value);d&&use(d)}}><option value="">Use a saved address</option>{addrs.map(x=><option key={x.id} value={x.id}>{x.address_line}, {x.city}</option>)}</select>}
      <input required minLength={2} className="input" placeholder="Full name" value={f.ship_name} onChange={on('ship_name')}/><input required minLength={7} className="input" placeholder="Phone, e.g. 0300 1234567" value={f.ship_phone} onChange={on('ship_phone')}/>
      <input required minLength={5} className="input" placeholder="Street address" value={f.ship_address} onChange={on('ship_address')}/><input required minLength={2} className="input" placeholder="City" value={f.ship_city} onChange={on('ship_city')}/>
      <h2 className="pt-4 text-xl font-bold">Payment</h2>
      <label className="flex items-center gap-3 rounded-md border border-brand p-4"><input type="radio" checked readOnly/>Cash on delivery</label>
      {['JazzCash','Easypaisa','Card'].map(m=><label key={m} className="flex items-center gap-3 rounded-md border border-neutral-800 p-4 text-neutral-500"><input type="radio" disabled/>{m} (coming soon)</label>)}</div>
    <aside className="space-y-3 self-start rounded-md bg-neutral-900 p-5"><h2 className="text-xl font-bold">Order summary</h2>
      {cart.items.map(i=><p key={i.id} className="flex justify-between text-sm"><span>{i.name} ({i.size}) × {i.quantity}</span><span>{money(i.line_total)}</span></p>)}
      <div className="flex gap-2"><input className="input !py-2" placeholder="Coupon code" value={code} onChange={e=>setCode(e.target.value)}/><button type="button" className="btn-ghost !px-4" onClick={apply}>Apply</button></div>{cm&&<p className="text-sm text-brand">{cm}</p>}
      <p className="flex justify-between border-t border-neutral-800 pt-3"><span>Subtotal</span><span>{money(cart.subtotal)}</span></p>
      {disc>0&&<p className="flex justify-between"><span>Discount</span><span>− {money(disc)}</span></p>}
      <p className="flex justify-between"><span>Shipping</span><span>{ship?money(ship):'Free'}</span></p>
      <p className="flex justify-between text-xl font-black"><span>Total</span><span>{money(total)}</span></p>
      {err&&<p className="text-red-400" role="alert">{err}</p>}<button className="btn w-full" disabled={busy}>{busy?'Placing order…':'Place order'}</button></aside></form>}
