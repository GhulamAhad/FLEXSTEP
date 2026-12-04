import {useEffect,useState} from 'react';import {api} from '../services/api';import {Link,Outlet,useNavigate} from 'react-router-dom';
import logo from '../assets/logo.webp';import {useAuth} from '../context/AuthContext';import {useCart} from '../context/CartContext';
export default function Layout(){
  const {user}=useAuth(),{count}=useCart(),nav=useNavigate(),[open,setOpen]=useState(false),[q,setQ]=useState(''),[wa,setWa]=useState('');
  useEffect(()=>{api('/store-info').then(s=>setWa(s.whatsapp||'')).catch(()=>{})},[]);
  const go=e=>{e.preventDefault();nav('/shop?q='+encodeURIComponent(q));setOpen(false)};
  const L=({to,children})=><Link to={to} onClick={()=>setOpen(false)} className="font-semibold hover:text-brand">{children}</Link>;
  const search=<form onSubmit={go}><input className="input !py-2" placeholder="Search shoes" aria-label="Search shoes" value={q} onChange={e=>setQ(e.target.value)}/></form>;
  return <>
    <header className="sticky top-0 z-40 border-b border-neutral-800 bg-black">
      <div className="mx-auto flex max-w-7xl items-center gap-5 px-4 py-1">
        <Link to="/"><img src={logo} alt="FlexStep" className="h-14"/></Link>
        <nav className="hidden gap-6 md:flex"><L to="/shop">Shop</L><L to="/shop?sort=popular">Best sellers</L><L to="/shop?featured=true">Featured</L></nav>
        <div className="ml-auto hidden w-60 md:block">{search}</div>
        <div className="ml-auto flex items-center gap-4 md:ml-0">{user?.role==='admin'&&<L to="/admin">Admin</L>}<L to="/wishlist">Wishlist</L>
          <Link to="/cart" className="font-semibold hover:text-brand">Cart{count>0&&<span className="ml-1 rounded-full bg-brand px-2 text-sm font-extrabold text-black">{count}</span>}</Link>
          {user?<Link to="/account" className="hidden font-semibold hover:text-brand sm:block">{user.full_name.split(' ')[0]}</Link>:<Link to="/login" className="btn !px-4 !py-2">Log in</Link>}
          <button className="text-2xl md:hidden" aria-label="Menu" onClick={()=>setOpen(!open)}>{open?'✕':'☰'}</button></div>
      </div>
      {open&&<div className="space-y-4 border-t border-neutral-800 p-4 md:hidden">{search}<div className="flex flex-col gap-4 text-lg"><L to="/shop">Shop</L><L to="/shop?sort=popular">Best sellers</L><L to="/shop?featured=true">Featured</L>{user&&<L to="/account">My account</L>}</div></div>}
    </header>
    <main className="min-h-[70vh]"><Outlet/></main>
    {wa&&<a href={`https://wa.me/${wa}?text=${encodeURIComponent('Hi FlexStep, I need help with an order')}`} target="_blank" rel="noopener noreferrer" className="fixed bottom-5 right-5 z-40 rounded-full bg-[#25D366] px-5 py-3 font-extrabold italic text-black shadow-lg">Chat on WhatsApp</a>}
    <footer className="mt-20 border-t border-neutral-800 py-10 text-center text-neutral-400"><img src={logo} alt="FlexStep" className="mx-auto h-20"/>
      <p className="mt-2">Cash on delivery across Pakistan. Free shipping on big orders.</p><p className="mt-1 text-sm">© {new Date().getFullYear()} FlexStep</p></footer></>}
