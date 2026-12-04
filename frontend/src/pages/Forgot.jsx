import {useState} from 'react';import {Link} from 'react-router-dom';import {api} from '../services/api';import usePageTitle from '../hooks/usePageTitle';
export default function Forgot(){
  usePageTitle('Forgot password');const [email,setEmail]=useState(''),[msg,setMsg]=useState(''),[err,setErr]=useState('');
  const submit=e=>{e.preventDefault();setErr('');api('/auth/forgot-password',{method:'POST',body:{email}}).then(r=>setMsg(r.message)).catch(x=>setErr(x.message))};
  return <form onSubmit={submit} className="mx-auto max-w-md space-y-4 px-4 py-12"><h1 className="title">Reset your password</h1><p className="text-neutral-400">Enter your email and we will send a link that works for 30 minutes.</p>
    <input required type="email" className="input" placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)}/>{err&&<p className="text-red-400">{err}</p>}{msg&&<p className="text-brand" role="status">{msg}</p>}
    <button className="btn w-full">Send reset link</button><Link to="/login" className="block text-neutral-400 underline hover:text-brand">Back to log in</Link></form>}
