// Same-origin test double only, never shipped inside extension.
let frame
window.chrome={
 storage:{local:{
  async get(k){return JSON.parse(localStorage.state||'{}')},
  async set(p){localStorage.state=JSON.stringify({...await this.get(),...p})}
 }},
 tabs:{
  async create({url}){frame=document.createElement('iframe');frame.src=url;document.body.append(frame);return {id:1}},
  async get(){return {url:frame.contentWindow.location.href,status:frame.contentDocument.readyState}},
  async update(id,{url}){frame.src=url},
  async remove(){frame.remove()}
 },
 scripting:{async executeScript({func,args}){
   return [{result:await frame.contentWindow.eval('('+func.toString()+')')(...args)}]
 }}
}
