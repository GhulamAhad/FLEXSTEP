import {NavLink,Navigate,Outlet,Link} from 'react-router-dom';import {useAuth} from '../context/AuthContext';import logo from '../assets/logo.webp';
const links=[['/admin','Dashboard'],['/admin/products','Products'],['/admin/orders','Orders'],['/admin/catalog','Categories & brands'],['/admin/marketing','Coupons & banners'],['/admin/reviews','Reviews'],['/admin/customers','Customers']];
export default function AdminLayout(){
  const {user,ready,logout}=useAuth();if(!ready)return null;if(user?.role!=='admin')return <Navigate to="/" replace/>;
  return <div className="min-h-screen md:flex">
    <aside className="border-b border-neutral-800 bg-neutral-950 md:w-60 md:shrink-0 md:border-b-0 md:border-r">
      <div className="flex items-center justify-between px-4 md:block"><img src={logo} alt="FlexStep admin" className="h-14 md:h-20"/><Link to="/" className="text-sm text-neutral-400 hover:text-brand md:mt-1 md:block">View store</Link></div>
      <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-col md:pb-0">{links.map(([to,t])=><NavLink key={to} end={to==='/admin'} to={to} className={({isActive})=>`whitespace-nowrap rounded-md px-4 py-3 font-semibold ${isActive?'bg-brand text-black':'hover:text-brand'}`}>{t}</NavLink>)}
        <button onClick={logout} className="rounded-md px-4 py-3 text-left text-neutral-400 hover:text-brand">Log out</button></nav></aside>
    <main className="min-w-0 flex-1 p-4 md:p-8"><Outlet/></main></div>}
