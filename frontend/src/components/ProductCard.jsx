import {Link} from 'react-router-dom';import {money} from '../services/api';
export default function ProductCard({p}){
  const img=p.images.find(i=>i.is_primary)||p.images[0];
  const off=p.discount_price?Math.round((1-p.discount_price/p.price)*100):0;
  return <Link to={`/product/${p.slug}`} className="group block">
    <div className="relative aspect-square overflow-hidden rounded-md bg-neutral-900">
      {img?<img src={img.url} alt={p.name} loading="lazy" className="h-full w-full object-cover transition group-hover:scale-105"/>:<div className="grid h-full place-items-center text-neutral-600">No image</div>}
      {off>0&&<span className="absolute left-2 top-2 rounded bg-brand px-2 py-1 text-sm font-extrabold italic text-black">{off}% off</span>}
      {!p.in_stock&&<span className="absolute inset-x-0 bottom-0 bg-black/80 py-1 text-center text-sm">Sold out</span>}
    </div>
    <h3 className="mt-3 font-semibold group-hover:text-brand">{p.name}</h3>
    <p className="font-extrabold">{money(p.final_price)} {off>0&&<s className="ml-1 text-sm font-normal text-neutral-500">{money(p.price)}</s>}</p>
  </Link>}
export function Grid({items}){return <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-4">{items.map(p=><ProductCard key={p.id} p={p}/>)}</div>}
