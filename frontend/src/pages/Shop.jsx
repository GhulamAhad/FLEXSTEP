import {useEffect,useState} from 'react';import {useSearchParams} from 'react-router-dom';import {api} from '../services/api';
import {Grid} from '../components/ProductCard';import usePageTitle from '../hooks/usePageTitle';
export default function Shop(){
  usePageTitle('Shop');const [sp,setSp]=useSearchParams(),[data,setData]=useState(null),[cats,setCats]=useState([]),[brands,setBrands]=useState([]),[err,setErr]=useState('');
  useEffect(()=>{api('/categories').then(setCats).catch(()=>{});api('/brands').then(setBrands).catch(()=>{})},[]);
  const qs=sp.toString();
  useEffect(()=>{setData(null);setErr('');api('/products?'+qs).then(setData).catch(e=>setErr(e.message))},[qs]);
  const set=(k,v)=>{const n=new URLSearchParams(sp);v?n.set(k,v):n.delete(k);if(k!=='page')n.delete('page');setSp(n)};
  const page=+(sp.get('page')||1);
  const Sel=({k,label,opts})=><label className="block"><span className="mb-1 block text-sm text-neutral-400">{label}</span>
    <select className="input" value={sp.get(k)||''} onChange={e=>set(k,e.target.value)}><option value="">All</option>{opts.map(([v,t])=><option key={v} value={v}>{t}</option>)}</select></label>;
  const sizes=Array.from({length:12},(_,i)=>String(36+i));
  return <div className="mx-auto max-w-7xl px-4 py-8"><h1 className="title mb-6">Shop shoes</h1>
    <div className="grid gap-8 lg:grid-cols-[250px_1fr]">
      <aside className="grid grid-cols-2 gap-3 self-start lg:grid-cols-1">
        <label className="col-span-2 block lg:col-span-1"><span className="mb-1 block text-sm text-neutral-400">Search</span><input className="input" defaultValue={sp.get('q')||''} key={sp.get('q')} onKeyDown={e=>e.key==='Enter'&&set('q',e.target.value)} onBlur={e=>e.target.value!==(sp.get('q')||'')&&set('q',e.target.value)}/></label>
        <Sel k="category" label="Category" opts={cats.map(c=>[c.slug,c.name])}/><Sel k="brand_id" label="Brand" opts={brands.map(b=>[b.id,b.name])}/>
        <Sel k="size" label="Size in stock" opts={sizes.map(s=>[s,s])}/>
        <label className="block"><span className="mb-1 block text-sm text-neutral-400">Color</span><input className="input" defaultValue={sp.get('color')||''} onBlur={e=>set('color',e.target.value)}/></label>
        <label className="block"><span className="mb-1 block text-sm text-neutral-400">Min price</span><input type="number" min="0" className="input" defaultValue={sp.get('min_price')||''} onBlur={e=>set('min_price',e.target.value)}/></label>
        <label className="block"><span className="mb-1 block text-sm text-neutral-400">Max price</span><input type="number" min="0" className="input" defaultValue={sp.get('max_price')||''} onBlur={e=>set('max_price',e.target.value)}/></label>
        <Sel k="sort" label="Sort by" opts={[['latest','Latest'],['popular','Most popular'],['price_asc','Price, low to high'],['price_desc','Price, high to low']]}/>
        <button className="btn-ghost col-span-2 lg:col-span-1" onClick={()=>setSp({})}>Clear filters</button></aside>
      <section>{err&&<p className="text-red-400">{err}</p>}{!data&&!err&&<p className="text-neutral-400">Loading shoes…</p>}
        {data&&(data.items.length?<><p className="mb-4 text-neutral-400">{data.total} {data.total===1?'pair':'pairs'} found</p><Grid items={data.items}/>
          <div className="mt-10 flex items-center justify-center gap-4"><button className="btn-ghost" disabled={page<=1} onClick={()=>set('page',page-1)}>Previous</button><span>Page {data.page} of {data.pages}</span><button className="btn-ghost" disabled={page>=data.pages} onClick={()=>set('page',page+1)}>Next</button></div></>
          :<p className="text-neutral-400">No shoes match these filters. Clear a filter or two to see more.</p>)}</section></div></div>}
