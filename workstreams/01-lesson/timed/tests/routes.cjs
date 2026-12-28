const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const local='http://127.0.0.1:8766/',bv='https://www.bilibili.com/zh-Hant/video/BV1LU4y1q74d/'
const js=['routes','timer','folder','panel'].map(x=>fs.readFileSync('timed/'+x+'.js','utf8')).join('\n')
async function panel(href,saved={}){
 const ui={yes:{},arm:{disabled:true}}
 const ctx={URL,console,Date,window:{},location:{hash:'#29'},document:{getElementById:id=>ui[id]??={}},
 chrome:{scripting:{executeScript:async({target})=>{
 assert.equal(target.tabId,29)
 return [{result:{href,title:'fixture',links:[local+'?p=2',bv+'?p=2',bv.replace('74d','74e')+'?p=3']}}]
 }},storage:{local:{get:async key=>({[key]:saved[key.split('#').pop()]})}},downloads:{search:async({id})=>[{state:id===1?'complete':'interrupted',exists:true}]}}}
 await vm.runInNewContext(js,ctx)
 if(ui.choose?.onclick){assert.ok(ui.arm.disabled);ctx.window.showDirectoryPicker=async()=>({name:'test',queryPermission:async()=>'granted'});ctx.verified=async(_,id)=>id===1;await ui.choose.onclick()}
 return {ui,ctx}
}
;(async()=>{
 for(const url of [local,local+'?p=1',local+'index.html?p=2',local+'測試1.webm',local+'測試2.webm',local.replace('8766','8765'),bv,bv.replace('zh-Hant/','')]){
  const {ui}=await panel(url)
  assert.equal(ui.arm.disabled,false,url)
 }
 for(const url of [local+'foo.webm',local+'?p=3',local.replace('8766','8767'),bv.replace('.com','.com.invalid'),bv+'?p=1&p=2',bv+'extra',bv.replace('https','http')]){
  const {ui}=await panel(url)
  assert.ok(ui.arm.disabled&&ui.msg.textContent.startsWith('中止'),url+' '+ui.msg.textContent)
 }
 console.log('PASS panel init 8 allowed and 7 refused with explanation')
 for(const url of [local,bv]){
  const {ui,ctx}=await panel(url,{1:1,2:2})
  assert.match(ui.target.textContent,/連續可選至 2/)
  assert.equal(ui.resume.disabled,false)
  ctx.schedule=(_,at,q,initial)=>{
   assert.equal(at,Date.parse('2026-12-27T19:26:00Z'))
   assert.equal(initial.url,url)
   assert.equal(q.length,1)
   assert.equal(q[0].url,url+'?p=2')
   ctx.ok=true
  }
  ui.last.value=2;ui.resume.checked=ui.yes.checked=true
  ui.when.value='2026-12-28T03:26'
  ui.arm.onclick()
  assert.ok(ctx.ok)
 }
 console.log('PASS Taiwan time and resume from episode 2 after first download, same series only')
})().catch(e=>{console.error(e);process.exitCode=1})
