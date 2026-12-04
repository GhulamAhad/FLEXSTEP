import {useState} from 'react';import useLoad from '../hooks/useLoad';import {api} from '../services/api';
function Manager({title,path,list,reload}){
  const [name,setName]=useState(''),[err,setErr]=useState('');
  const add=e=>{e.preventDefault();api('/admin/'+path,{method:'POST',body:{name}}).then(()=>{setName('');setErr('');reload()}).catch(x=>setErr(x.message))};
  const rename=i=>{const n=window.prompt('New name',i.name);n&&api(`/admin/${path}/${i.id}`,{method:'PUT',body:{...i,name:n}}).then(reload).catch(x=>setErr(x.message))};
  const del=i=>api(`/admin/${path}/${i.id}`,{method:'DELETE'}).then(reload).catch(x=>setErr(x.message));
  return <section><h2 className="mb-3 text-xl font-bold">{title}</h2><form onSubmit={add} className="mb-3 flex gap-2"><input required className="input" placeholder={'New '+title.toLowerCase().slice(0,-1)+' name'} value={name} onChange={e=>setName(e.target.value)}/><button className="btn">Add</button></form>
    {err&&<p className="mb-2 text-red-400" role="alert">{err}</p>}<ul className="divide-y divide-neutral-800">{(list||[]).map(i=><li key={i.id} className="flex items-center justify-between py-2"><span>{i.name}</span><span className="space-x-3 text-sm"><button className="underline hover:text-brand" onClick={()=>rename(i)}>Rename</button><button className="underline hover:text-red-400" onClick={()=>del(i)}>Delete</button></span></li>)}</ul></section>}
export default function Catalog(){
  const [c,rc]=useLoad('/categories'),[b,rb]=useLoad('/brands');
  return <div><h1 className="title mb-6">Categories and brands</h1><div className="grid gap-10 lg:grid-cols-2"><Manager title="Categories" path="categories" list={c} reload={rc}/><Manager title="Brands" path="brands" list={b} reload={rb}/></div></div>}
