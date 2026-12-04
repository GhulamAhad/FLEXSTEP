import {useEffect,useState} from 'react';import {Link} from 'react-router-dom';import {api} from '../services/api';import {Grid} from '../components/ProductCard';import usePageTitle from '../hooks/usePageTitle';
export default function Wishlist(){
  usePageTitle('Wishlist');const [items,setItems]=useState(null);
  const load=()=>api('/wishlist').then(setItems).catch(()=>setItems([]));useEffect(()=>{load()},[]);
  return <div className="mx-auto max-w-7xl px-4 py-8"><h1 className="title mb-6">Your wishlist</h1>{items&&!items.length&&<p className="text-neutral-400">Nothing saved yet. <Link to="/shop" className="text-brand underline">Browse shoes</Link></p>}
    {items?.length>0&&<><Grid items={items}/><div className="mt-6 flex flex-wrap gap-3">{items.map(p=><button key={p.id} className="text-sm text-neutral-400 underline hover:text-brand" onClick={()=>api('/wishlist/'+p.id,{method:'DELETE'}).then(load)}>Remove {p.name}</button>)}</div></>}</div>}
