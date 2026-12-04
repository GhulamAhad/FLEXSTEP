const KEY='flexstep_token';
export const getToken=()=>localStorage.getItem(KEY);
export const setToken=t=>t?localStorage.setItem(KEY,t):localStorage.removeItem(KEY);
export async function api(path,{method='GET',body,form}={}){
  const h={};const t=getToken();if(t)h.Authorization='Bearer '+t;
  let b;if(form)b=form;else if(body){h['Content-Type']='application/json';b=JSON.stringify(body)}
  let r;try{r=await fetch('/api'+path,{method,headers:h,body:b})}catch{throw new Error('Cannot reach the server. Check your connection and try again.')}
  if(r.status===204)return null;
  const d=await r.json().catch(()=>({}));
  if(!r.ok){const m=Array.isArray(d.detail)?d.detail.map(e=>e.msg).join(', '):d.detail;throw new Error(m||'Something went wrong. Please try again.')}
  return d}
export const money=n=>'Rs. '+Number(n).toLocaleString('en-PK');
