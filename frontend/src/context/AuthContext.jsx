import {createContext,useContext,useEffect,useState} from 'react';import {api,getToken,setToken} from '../services/api';
const Ctx=createContext();export const useAuth=()=>useContext(Ctx);
export function AuthProvider({children}){
  const [user,setUser]=useState(null),[ready,setReady]=useState(false);
  useEffect(()=>{if(!getToken()){setReady(true);return}api('/auth/me').then(setUser).catch(()=>setToken(null)).finally(()=>setReady(true))},[]);
  const done=r=>{setToken(r.access_token);setUser(r.user);return r.user};
  const login=(email,password)=>api('/auth/login',{method:'POST',form:new URLSearchParams({username:email,password})}).then(done);
  const register=b=>api('/auth/register',{method:'POST',body:b}).then(done);
  const logout=()=>{setToken(null);setUser(null)};
  return <Ctx.Provider value={{user,setUser,ready,login,register,logout}}>{children}</Ctx.Provider>}
