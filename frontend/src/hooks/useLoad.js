import {useEffect,useState} from 'react';import {api} from '../services/api';
export default function useLoad(path){const [d,setD]=useState(null);const load=()=>api(path).then(setD).catch(()=>setD([]));useEffect(()=>{load()},[path]);return [d,load]}
