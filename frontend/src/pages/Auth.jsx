import {useState} from 'react';import {Link,useNavigate} from 'react-router-dom';import {useAuth} from '../context/AuthContext';import usePageTitle from '../hooks/usePageTitle';
export default function Auth({mode}){
  const reg=mode==='register';usePageTitle(reg?'Create account':'Log in');const {login,register}=useAuth(),nav=useNavigate();
  const [f,setF]=useState({full_name:'',email:'',phone:'',password:''}),[err,setErr]=useState(''),[busy,setBusy]=useState(false);const on=k=>e=>setF({...f,[k]:e.target.value});
  const submit=async e=>{e.preventDefault();setBusy(true);setErr('');
    try{const u=reg?await register({...f,phone:f.phone||null}):await login(f.email,f.password);nav(u.role==='admin'?'/account':'/')}catch(x){setErr(x.message);setBusy(false)}};
  return <form onSubmit={submit} className="mx-auto max-w-md space-y-4 px-4 py-12"><h1 className="title">{reg?'Create your account':'Welcome back'}</h1>
    {reg&&<><input required minLength={2} className="input" placeholder="Full name" value={f.full_name} onChange={on('full_name')}/><input className="input" placeholder="Phone (optional)" value={f.phone} onChange={on('phone')}/></>}
    <input required type="email" className="input" placeholder="Email" value={f.email} onChange={on('email')}/><input required type="password" minLength={reg?8:1} className="input" placeholder={reg?'Password (8+ characters)':'Password'} value={f.password} onChange={on('password')}/>
    {err&&<p className="text-red-400" role="alert">{err}</p>}<button className="btn w-full" disabled={busy}>{reg?'Create account':'Log in'}</button>{!reg&&<Link className="block text-neutral-400 underline hover:text-brand" to="/forgot-password">Forgot password?</Link>}
    <p className="text-neutral-400">{reg?'Already have an account?':'New to FlexStep?'} <Link className="text-brand underline" to={reg?'/login':'/register'}>{reg?'Log in':'Create an account'}</Link></p></form>}
