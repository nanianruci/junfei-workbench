import {useEffect,useState} from 'react';
type Summary={productId:string;contentSha256?:string;ready:boolean;reason?:string;colors?:number;slotsPerColour?:number;acceptanceMode?:'user_directed_release';qualityExceptionCount?:number;images?:{colorKey:string;color:string;slot:number;url:string}[]};
export function useNativeGalleryReadiness(productId:string,accountId:number,selectionSha:string|undefined,online:boolean){
 const scope=JSON.stringify([productId,accountId,selectionSha]);
 const [value,setValue]=useState<{scope:string;data?:Summary;error?:string}>({scope:''});
 useEffect(()=>{
  const abort=new AbortController();let timer:ReturnType<typeof setTimeout>;
  setValue({scope});if(!selectionSha||!online)return()=>abort.abort();
  const read=async()=>{
   try{
    const r=await fetch('/api/image-engine/gallery?productId='+encodeURIComponent(productId),{signal:abort.signal,headers:{'X-Workspace-Account':String(accountId)}});
    const data:Summary=await r.json();if(!r.ok)throw Error(data.reason||'正式套图读取失败');
    if(data.productId!==productId||data.ready&&(data.contentSha256!==selectionSha||data.slotsPerColour!==7||!data.images||data.images.length!==(data.colors||0)*7))throw Error('正式套图版本或完整图序尚未核对');
    if(!abort.signal.aborted)setValue({scope,data});
   }catch(error){if(!abort.signal.aborted)setValue({scope,error:(error as Error).message});}
   finally{if(!abort.signal.aborted)timer=setTimeout(read,5000);}
  };void read();return()=>{abort.abort();clearTimeout(timer);};
 },[scope,online]);
 const current=value.scope===scope?value:undefined;
 return {data:current?.data,ready:current?.data?.ready===true,reason:current?.error||current?.data?.reason||'正在核对原任务、全色套图和 SKU…'};
}
