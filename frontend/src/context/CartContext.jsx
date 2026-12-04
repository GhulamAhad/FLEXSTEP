import {createContext,useContext,useEffect,useState} from 'react';import {api} from '../services/api';import {useAuth} from './AuthContext';
const Ctx=createContext();export const useCart=()=>useContext(Ctx);const EMPTY={items:[],subtotal:0};
export function CartProvider({children}){
  const {user}=useAuth();const [cart,setCart]=useState(EMPTY);
  const reload=()=>api('/cart').then(setCart).catch(()=>{});
  useEffect(()=>{user?reload():setCart(EMPTY)},[user]);
  const add=b=>api('/cart/items',{method:'POST',body:b}).then(setCart);
  const setQty=(id,quantity)=>api('/cart/items/'+id,{method:'PUT',body:{quantity}}).then(setCart);
  const remove=id=>api('/cart/items/'+id,{method:'DELETE'}).then(setCart);
  const count=cart.items.reduce((n,i)=>n+i.quantity,0);
  return <Ctx.Provider value={{cart,count,add,setQty,remove,reload}}>{children}</Ctx.Provider>}
