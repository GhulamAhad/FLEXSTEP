import {useState} from 'react';import {Link,useSearchParams} from 'react-router-dom';import {api} from '../services/api';import usePageTitle from '../hooks/usePageTitle';
export default function Reset(){
  usePageTitle('Choose a new password');const [sp]=useSearchParams(),[pw,setPw]=useState(''),[msg,setMsg]=useState(''),[err,setErr]=useState('');
  const submit=e=>{e.preventDefault();setErr('');api('/auth/reset-password',{method:'POST',body:{token:sp.get('token')||'',new_password:pw}}).then(r=>setMsg(r.message)).catch(x=>setErr(x.message))};
  return <form onSubmit={submit} className="mx-auto max-w-md space-y-4 px-4 py-12"><h1 className="title">Choose a new password</h1>
    <input required type="password" minLength={8} className="input" placeholder="New password (8+ characters)" value={pw} onChange={e=>setPw(e.target.value)}/>{err&&<p className="text-red-400" role="alert">{err}</p>}
    {msg?<p className="text-brand" role="status">{msg} <Link className="underline" to="/login">Log in</Link></p>:<button className="btn w-full">Save password</button>}</form>}
