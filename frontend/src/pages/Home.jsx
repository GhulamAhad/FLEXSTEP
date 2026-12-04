import {useEffect,useState} from 'react';import {Link} from 'react-router-dom';import {api} from '../services/api';
import {Grid} from '../components/ProductCard';import logo from '../assets/logo.webp';import usePageTitle from '../hooks/usePageTitle';
function Row({title,params,more}){
  const [items,setItems]=useState([]);useEffect(()=>{api('/products?page_size=4&'+params).then(r=>setItems(r.items)).catch(()=>{})},[params]);
  if(!items.length)return null;
  return <section className="mx-auto mt-16 max-w-7xl px-4"><div className="mb-5 flex items-end justify-between"><h2 className="title">{title}</h2><Link className="text-brand hover:underline" to={'/shop?'+(more||params)}>See all</Link></div><Grid items={items}/></section>}
export default function Home(){
  usePageTitle();const [banners,setBanners]=useState([]),[cats,setCats]=useState([]);
  useEffect(()=>{api('/banners').then(setBanners).catch(()=>{});api('/categories').then(setCats).catch(()=>{})},[]);
  const b=banners[0];
  return <>
    <section className="slant relative overflow-hidden bg-neutral-950 pb-16 pt-10" style={b?{backgroundImage:`linear-gradient(90deg,#000 20%,#0008),url(${b.image_url})`,backgroundSize:'cover',backgroundPosition:'center'}:{}}>
      <div className="mx-auto grid max-w-7xl items-center gap-8 px-4 md:grid-cols-2">
        <div><h1 className="text-5xl font-black italic leading-none md:text-7xl">{b?b.title:<>Flex your <span className="text-brand">next step.</span></>}</h1>
          <p className="mt-5 max-w-md text-lg text-neutral-300">{b?b.subtitle:'Sneakers, sports, formal and casual pairs, delivered to your door. Pay when they arrive.'}</p>
          <Link to={b?.link_url||'/shop'} className="btn mt-8">Shop now</Link></div>
        {!b&&<img src={logo} alt="" className="mx-auto w-full max-w-md"/>}
      </div></section>
    {cats.length>0&&<section className="mx-auto mt-14 max-w-7xl px-4"><h2 className="title mb-5">Find your pair</h2>
      <div className="flex flex-wrap gap-3">{cats.map(c=><Link key={c.id} to={'/shop?category='+c.slug} className="btn-ghost">{c.name}</Link>)}</div></section>}
    <Row title="Featured" params="featured=true"/><Row title="New arrivals" params="sort=latest"/><Row title="Best sellers" params="sort=popular"/>
    {!cats.length&&<p className="mx-auto mt-16 max-w-xl px-4 text-center text-neutral-400">The store is being stocked. Add categories and products in the admin to see them here.</p>}</>}
