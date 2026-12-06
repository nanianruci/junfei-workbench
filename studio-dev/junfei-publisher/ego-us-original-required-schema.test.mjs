import test from 'node:test';import assert from 'node:assert/strict';import vm from 'node:vm';
import {installUsRequiredSchema,usRequiredSchemaReady,installRequiredAttributesSaveGuard} from './ego-publication-required-attributes.mjs';
test('original US schema observation accepts only its actual US locale and product type',()=>{
 for(const country of ['US','GB']){
  class XHR{open(){}send(){}addEventListener(event,fn){this.callback=fn;}}
  const context=vm.createContext({window:{},XMLHttpRequest:XHR,URL,location:{href:'https://www.junfeikuajing.com'},country});
  vm.runInContext('('+installUsRequiredSchema.toString()+')("token")',context);
  vm.runInContext(`const x=new XMLHttpRequest();x.open('GET','https://app.junfeikuajing.com/api/amazon/category/get-product-type?country_code=US&product_type_name=COAT');x.send();x.status=200;x.responseText=JSON.stringify({code:0,data:{country_code:country,locale:country==='US'?'en_US':'en_GB',hash:'actual',product_type_name:'COAT'}});x.callback();`,context);
  const ready=()=>vm.runInContext('('+usRequiredSchemaReady.toString()+')("token")',context);
  if(country==='US')assert.equal(ready(),true);else assert.throws(ready,/身份/);
 }
});
test('original US save permits only its own Clothing exemption read, never apply or a GB category',()=>{
 for(const [path,category,allowed]of [['check','Clothing',true],['check','Fashion',false],['apply','Clothing',false]]){
  let sent=0;class XHR{open(){}addEventListener(){}send(){sent++;}}
  const source={seller_id:'original',country_code:'US',product_type_name:'COAT',brand:'Generic'};
  const context=vm.createContext({window:{fetch(){}},XMLHttpRequest:XHR,URL,Date,location:{href:'https://www.junfeikuajing.com'},plan:{source,guardId:'original'},payload:{...source,primary_category_name:category},url:'https://app.junfeikuajing.com/api/amazon/category/upc-exemption/'+path});
  vm.runInContext('('+installRequiredAttributesSaveGuard.toString()+')(plan)',context);
  const send=()=>vm.runInContext('const x=new XMLHttpRequest();x.open("POST",url);x.send(JSON.stringify(payload));',context);
  if(allowed){send();assert.equal(sent,1);}else{assert.throws(send);assert.equal(sent,0);}
 }
});
