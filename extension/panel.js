const $=id=>document.getElementById(id), wait=ms=>new Promise(r=>setTimeout(r,ms))
let tab,queue=[],cancel=false
const show=msg=>$('status').textContent=msg
async function run(fn){
  $('start').disabled=$('scan').disabled=true
  cancel=false
  try{await fn()}catch(e){
    show('中止 '+e.message)
    await chrome.storage.local.set({error:e.message})
  }finally{$('scan').disabled=false;$('start').disabled=!queue.length}
}
async function inject(func,...args){
  const [r]=await chrome.scripting.executeScript({target:{tabId:tab},func,args})
  if(r?.result==null) throw Error('頁面不可讀或已切換')
  return r.result
}
async function ready(url){
  for(let i=0;i<100&&!cancel;i++){
    await wait(200)
    const t=await chrome.tabs.get(tab)
    if(t.status==='complete'&&t.url===url&&await inject(()=>!!document.querySelector('video')?.readyState))return
  }
  throw Error('停止或載入逾時 '+url)
}
$('scan').onclick=()=>run(async()=>{
  queue=[];$('list').replaceChildren()
  const u=new URL($('url').value)
  if(!(u.origin==='http://127.0.0.1:8765'&&u.pathname==='/'||
     u.origin==='https://www.bilibili.com'&&/^\/video\/BV\w+\/?$/.test(u.pathname)))throw Error('不支援的系列網址')
  u.search=u.hash=''
  if(!u.pathname.endsWith('/'))u.pathname+='/'
  tab=(await chrome.tabs.create({url:u.href,active:false})).id
  await ready(u.href)
  const entries=await inject(()=>[...document.links].filter(a=>a.getClientRects().length&&a.origin===location.origin&&a.pathname.replace(/\/$/,'')===location.pathname.replace(/\/$/,'')).map(a=>[Number(new URL(a.href).searchParams.get('p')),a.innerText]))
  for(const [id,title] of new Map(entries)){
    if(!Number.isSafeInteger(id)||id<1)continue
    queue.push({id,title,url:u.href+'?p='+id})
  }
  queue.sort((a,b)=>a.id-b.id)
  for(const item of queue){
    const li=document.createElement('li')
    li.textContent=item.url+' '+item.title;$('list').append(li)
  }
  show(queue.length+' 集可見，未列出的集數未驗證')
})
$('stop').onclick=()=>{cancel=true;if(tab)chrome.tabs.remove(tab).catch(()=>{})}
$('start').onclick=()=>run(async()=>{
  const capture=$('record').checked
  const selected=queue.filter(e=>e.id>=Number($('first').value)&&e.id<=Number($('last').value))
  if(!selected.length)throw Error('範圍內無可見集數')
  const share=$('share').checked
  if(share&&(!capture||!queue[0]?.url.startsWith('http://127.0.0.1:8765/')))throw Error('僅可分享已授權本機測試頁')
  const session=share?await pickFixture():null
  try{
  for(const {id,url} of selected){
    if(cancel)throw Error('手動停止')
    if(capture&&!url.startsWith('http://127.0.0.1:8765/'))throw Error('僅支援本機錄製')
    const prior=(await chrome.storage.local.get(url))[url]
    if(!capture&&prior?.ended)continue
    await chrome.tabs.update(tab,{url})
    await ready(url)
    const finish=session?.start(id)
    const result=await inject(async(id,capture,offset)=>{
      try{
        const v=document.querySelector('video')
        v.pause()
        v.currentTime=offset
        if(v.seeking)await new Promise(r=>v.addEventListener('seeked',r,{once:true}))
        window.needle={done:!capture}
        if(capture){
          const stream=v.captureStream()
          if(!stream.getAudioTracks().length)throw Error('缺音軌')
          const rec=new MediaRecorder(stream,{mimeType:'video/webm'}), chunks=[]
          rec.ondataavailable=e=>chunks.push(e.data)
          rec.onstop=()=>{
            const a=document.createElement('a')
            a.href=URL.createObjectURL(new Blob(chunks,{type:'video/webm'}))
            a.download='PN-'+id+'.webm';a.click()
            window.needle.done=true
          }
          v.addEventListener('ended',()=>rec.stop(),{once:true})
          rec.start(500)
        }
        try{await v.play()}catch(e){
          if(e.name!=='NotAllowedError')throw e
          // User can start via native video controls while progress polling runs.
        }
        return 'ok'
      }catch(e){return e.message}
    },id,capture&&!share,capture?0:prior?.time||0)
    if(result!=='ok')throw Error(result)
    let last=-1,stall=0
    while(true){
      await wait(300)
      const s=await inject(()=>{
        const v=document.querySelector('video')
        return {url:location.href,time:v.currentTime,ended:v.ended,done:window.needle?.done,error:v.error?.message}
      })
      if(s.url!==url||s.error||cancel)throw Error(s.error||'頁面變更或停止')
      if(s.time===last&&++stall>60)throw Error('播放停滯')
      if(last!==s.time)stall=0
      last=s.time
      await chrome.storage.local.set({[url]:s})
      show(JSON.stringify(s))
      if(s.ended&&s.done){await finish?.();await wait(600);break}
    }
  }
  }finally{session?.close()}
  show('播放完畢，請核對下載與覆蓋報告')
})
