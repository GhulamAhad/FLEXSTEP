import {useState} from 'react';import {Link} from 'react-router-dom';import {useCart} from '../context/CartContext';import {money} from '../services/api';import usePageTitle from '../hooks/usePageTitle';
export default function Cart(){
  usePageTitle('Cart');const {cart,setQty,remove}=useCart(),[err,setErr]=useState('');
  const run=f=>f().then(()=>setErr('')).catch(e=>setErr(e.message));
  if(!cart.items.length)return <div className="p-16 text-center"><h1 className="title">Your cart is empty</h1><Link to="/shop" className="btn mt-6">Find your pair</Link></div>;
  return <div className="mx-auto max-w-4xl px-4 py-8"><h1 className="title mb-6">Your cart</h1>{err&&<p className="mb-3 text-red-400">{err}</p>}
    <ul className="divide-y divide-neutral-800">{cart.items.map(i=><li key={i.id} className="flex gap-4 py-4">
      <div className="h-24 w-24 shrink-0 overflow-hidden rounded bg-neutral-900">{i.image&&<img src={i.image} alt="" className="h-full w-full object-cover"/>}</div>
      <div className="flex-1"><Link to={'/product/'+i.slug} className="font-bold hover:text-brand">{i.name}</Link><p className="text-sm text-neutral-400">Size {i.size}, {i.color}</p><p>{money(i.unit_price)}</p>
        <div className="mt-2 flex items-center gap-3"><button className="btn-ghost !px-3 !py-1" aria-label="Fewer" disabled={i.quantity<2} onClick={()=>run(()=>setQty(i.id,i.quantity-1))}>−</button><span>{i.quantity}</span><button className="btn-ghost !px-3 !py-1" aria-label="More" onClick={()=>run(()=>setQty(i.id,i.quantity+1))}>+</button><button className="ml-3 text-sm text-neutral-400 underline hover:text-brand" onClick={()=>run(()=>remove(i.id))}>Remove</button></div></div>
      <p className="font-bold">{money(i.line_total)}</p></li>)}</ul>
    <div className="mt-6 flex items-center justify-between border-t border-neutral-800 pt-6"><p className="text-xl">Subtotal <b className="ml-2">{money(cart.subtotal)}</b></p><Link to="/checkout" className="btn">Checkout</Link></div></div>}
