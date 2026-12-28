from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'))
 page=b.new_page()
 page.goto('http://127.0.0.1:8766/')
 page.add_script_tag(path='timed/folder.js')
 print(page.evaluate("""async()=>{
 const results=[],db={}
 window.chrome.storage={local:{set:async obj=>Object.assign(db,obj)}}
 const dir=await navigator.storage.getDirectory()
 const assert=(x,label)=>{if(!x)throw Error(label);results.push(label)}
 const blob=await (await fetch('測試1.webm')).blob()
 const noop=()=>{}
 const one=await persist(dir,'A',1,blob,noop)
 assert(await verified(dir,db['folder:A#1']),'01 closed + readback')
 const fail=async (d,id,fn=()=>{})=>{
   try{await persist(d,'A',id,blob,fn)}catch(e){return e.message}
   throw Error('failure expected')
 }
 const deny={queryPermission:async()=>'denied'}
 assert((await fail(deny,2)).includes('失效')&&!db['folder:A#2'],'02 lost permission no progress')
 const disk={queryPermission:async()=>'granted',getFileHandle:async(name,opts)=>{
   if(!opts)throw new DOMException('missing','NotFoundError')
   return {getFile:async()=>({size:0}),createWritable:async()=>({write:async()=>{},close:async()=>{throw Error('disk full')},abort:async()=>{}})}
 }}
 assert(await fail(disk,2)==='disk full'&&!db['folder:A#2'],'close failure no progress')
 assert(await fail(dir,2,()=>{throw Error('cancel')})==='cancel'&&!db['folder:A#2'],'cancel no progress')
 const todo=[]
 for(const id of [1,2])if(!await verified(dir,db['folder:A#'+id]))todo.push(id)
 assert(todo.join()==='2','resume only 02')
 await persist(dir,'A',2,await (await fetch('測試2.webm')).blob(),noop)
 assert(await verified(dir,db['folder:A#2']),'02 closed + readback')
 const another=await persist(dir,'A',1,blob,noop)
 assert(one!==another&&(await (await dir.getFileHandle(one)).getFile()).size===blob.size,'original retained')
 assert(!await verified(dir,{...db['folder:A#1'],digest:'incorrect'}),'reject changed bytes')
 return results
}"""))
 b.close()

