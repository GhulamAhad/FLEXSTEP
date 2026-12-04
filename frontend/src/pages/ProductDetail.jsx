import {useEffect,useState} from 'react';import {useNavigate,useParams} from 'react-router-dom';import {api,money} from '../services/api';
import {useAuth} from '../context/AuthContext';import {useCart} from '../context/CartContext';import {Grid} from '../components/ProductCard';import Reviews from '../components/Reviews';import usePageTitle from '../hooks/usePageTitle';
export default function ProductDetail(){
  const {slug}=useParams(),nav=useNavigate(),{user}=useAuth(),{add}=useCart();
  const [p,setP]=useState(null),[err,setErr]=useState(''),[i,setI]=useState(0),[size,setSize]=useState(''),[color,setColor]=useState(''),[qty,setQty]=useState(1),[msg,setMsg]=useState(''),[rel,setRel]=useState([]);
  useEffect(()=>{setP(null);setErr('');setMsg('');setI(0);setSize('');setQty(1);
    api('/products/'+slug).then(async x=>{setP(x);setColor(x.colors[0]?.name||'');
      const c=(await api('/categories')).find(c=>c.id===x.category_id);
      if(c)setRel((await api('/products?category='+c.slug+'&page_size=5')).items.filter(y=>y.id!==x.id).slice(0,4))}).catch(e=>setErr(e.message))},[slug]);
  usePageTitle(p?.name);
  if(err)return <p className="p-10 text-center text-red-400">{err}</p>;if(!p)return <p className="p-10 text-center text-neutral-400">Loading…</p>;
  const sel=p.sizes.find(s=>s.size===size),max=Math.min(10,sel?.stock||1);
  const act=async kind=>{if(!user)return nav('/login');
    if(kind==='wish'){try{await api('/wishlist/'+p.id,{method:'POST'});setMsg('Saved to your wishlist')}catch(e){setMsg(e.message)}return}
    if(!size)return setMsg('Choose a size first');
    try{await add({product_id:p.id,size,color:color||'Default',quantity:qty});kind==='buy'?nav('/checkout'):setMsg('Added to your cart')}catch(e){setMsg(e.message)}};
  return <div className="mx-auto max-w-7xl px-4 py-8"><div className="grid gap-10 md:grid-cols-2">
    <div><div className="aspect-square overflow-hidden rounded-md bg-neutral-900">{p.images[i]&&<img src={p.images[i].url} alt={p.name} className="h-full w-full object-cover"/>}</div>
      <div className="mt-3 flex gap-2 overflow-x-auto">{p.images.map((m,k)=><button key={m.id} onClick={()=>setI(k)} className={`h-20 w-20 shrink-0 overflow-hidden rounded border-2 ${k===i?'border-brand':'border-transparent'}`}><img src={m.url} alt="" className="h-full w-full object-cover"/></button>)}</div></div>
    <div><h1 className="title">{p.name}</h1>
      <p className="mt-3 text-3xl font-black">{money(p.final_price)} {p.discount_price&&<s className="ml-2 text-lg font-normal text-neutral-500">{money(p.price)}</s>}</p>
      {p.description&&<p className="mt-4 max-w-prose text-neutral-300">{p.description}</p>}
      <h2 className="mb-2 mt-6 font-bold">Size</h2><div className="flex flex-wrap gap-2">{p.sizes.map(s=><button key={s.size} disabled={s.stock<1} onClick={()=>{setSize(s.size);setQty(1)}} className={`min-w-14 rounded-md border px-4 py-3 font-semibold disabled:text-neutral-600 disabled:line-through ${size===s.size?'border-brand bg-brand text-black':'border-neutral-700 hover:border-brand'}`}>{s.size}</button>)}</div>
      {sel&&<p className="mt-2 text-sm text-neutral-400">{sel.stock<=5?`Only ${sel.stock} left in this size`:'In stock'}</p>}
      {p.colors.length>0&&<><h2 className="mb-2 mt-6 font-bold">Color</h2><div className="flex flex-wrap gap-2">{p.colors.map(c=><button key={c.name} onClick={()=>setColor(c.name)} className={`flex items-center gap-2 rounded-md border px-4 py-2 ${color===c.name?'border-brand':'border-neutral-700'}`}>{c.hex_code&&<span className="h-4 w-4 rounded-full border border-neutral-500" style={{background:c.hex_code}}/>}{c.name}</button>)}</div></>}
      <div className="mt-6 flex items-center gap-3"><button className="btn-ghost !px-4" aria-label="Fewer" onClick={()=>setQty(Math.max(1,qty-1))}>−</button><span className="w-8 text-center text-lg font-bold">{qty}</span><button className="btn-ghost !px-4" aria-label="More" onClick={()=>setQty(Math.min(max,qty+1))}>+</button></div>
      <div className="mt-6 flex flex-wrap gap-3"><button className="btn flex-1" disabled={!p.in_stock} onClick={()=>act('cart')}>{p.in_stock?'Add to cart':'Sold out'}</button><button className="btn-ghost flex-1" disabled={!p.in_stock} onClick={()=>act('buy')}>Buy now</button><button className="btn-ghost" onClick={()=>act('wish')}>Save</button></div>
      {msg&&<p className="mt-4 font-semibold text-brand" role="status">{msg}</p>}</div></div>
    <Reviews productId={p.id}/>
    {rel.length>0&&<section className="mt-16"><h2 className="title mb-5">You may also like</h2><Grid items={rel}/></section>}</div>}
