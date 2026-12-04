import useLoad from '../hooks/useLoad';import {api,money} from '../services/api';
export default function Customers(){
  const [d,reload]=useLoad('/admin/customers');
  return <div><h1 className="title mb-6">Customers</h1>{d&&!d.length&&<p className="text-neutral-400">No customers have registered yet.</p>}
    <div className="overflow-x-auto"><table className="w-full text-left"><thead className="text-sm text-neutral-400"><tr><th className="pb-2">Name</th><th>Email</th><th>Phone</th><th>Orders</th><th>Spent</th><th/></tr></thead><tbody className="divide-y divide-neutral-800">
      {(d||[]).map(u=><tr key={u.id} className={u.is_active?'':'text-neutral-500'}><td className="py-3 pr-3 font-semibold">{u.full_name}</td><td className="pr-3">{u.email}</td><td className="pr-3">{u.phone||'-'}</td><td className="pr-3">{u.orders}</td><td className="pr-3">{money(u.spent)}</td>
        <td><button className="text-sm underline hover:text-brand" onClick={()=>api(`/admin/customers/${u.id}/active`,{method:'PUT',body:{is_active:!u.is_active}}).then(reload)}>{u.is_active?'Suspend':'Reactivate'}</button></td></tr>)}</tbody></table></div></div>}
