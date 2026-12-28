const $=id=>document.getElementById(id),tabId=Number(location.hash.slice(1))
const show=s=>$('msg').textContent=s
let key,completed=new Set(),current,queue,stop,expected,stopped=false
const removed=id=>{if(id===tabId)stop('指定分頁已關閉')}
const updated=(id,c)=>{if(id===tabId&&c.url&&c.url!==expected)stop('分頁已變更')}
async function call(fn,...args){
  if(stopped)throw Error('停止')
  const [r]=await chrome.scripting.executeScript({target:{tabId},func:fn,args})
  if(!r?.result)throw Error('無法核對指定分頁或播放器')
  return r.result
}
const io={
  show,
  watch(f){
    stop=why=>{stopped=true;f(why)}
    chrome.tabs.onRemoved.addListener(removed)
    chrome.tabs.onUpdated.addListener(updated)
    $('stop').onclick=()=>stop('手動取消')
    window.onpagehide=()=>stop('面板關閉')
  },
  cleanup(){
    chrome.tabs.onRemoved.removeListener(removed)
    chrome.tabs.onUpdated.removeListener(updated)
    window.onpagehide=null
  },
  async connect(){
    const id=await chrome.tabCapture.getMediaStreamId({targetTabId:tabId})
    if(stopped)throw Error('取消')
    return navigator.mediaDevices.getUserMedia({audio:{mandatory:{chromeMediaSource:'tab',chromeMediaSourceId:id}},video:false})
  },
  state:item=>call(url=>{
    const v=document.querySelector('video')
    if(location.href!==url||!v||v.mediaKeys||v.error||!v.readyState)return false
    return {time:v.currentTime,paused:v.paused,ended:v.ended}
  },item.url),
  play:item=>call(async url=>{
    const v=document.querySelector('video')
    if(location.href!==url||!v?.paused||v.mediaKeys||v.muted||!v.volume)return false
    v.currentTime=0
    try{await v.play();return true}catch{return false}
  },item.url),
  pause:()=>chrome.scripting.executeScript({target:{tabId},func:url=>{
    if(location.href===url)document.querySelector('video')?.pause()
  },args:[expected]}).catch(()=>{}),
  async next(item){
    expected=item.url
    await chrome.tabs.update(tabId,{url:expected})
    for(let n=0;n<100&&!stopped;n++){
      await sleep(200)
      const t=await chrome.tabs.get(tabId)
      if(t.status==='complete'&&t.url===expected&&await call(()=>{
        const v=document.querySelector('video')
        if(v)v.pause()
        return {ready:!!v?.readyState}
      }).then(r=>r.ready))return
    }
    throw Error('換集失敗')
  },
  async save(item,blob){
    const check=()=>{if(stopped)throw Error('已停止')}
    show('正在寫入及核對第 '+item.id+' 集')
    await persist(destination,key,item.id,blob,check)
  }

}
$('stop').onclick=()=>window.close()
async function init(){
  const info=await call(()=>({href:location.href,title:document.title,links:[...document.links].filter(a=>a.getClientRects().length).map(a=>a.href)}))
  const u=new URL(info.href)
  const source=route(u.href)
  current=source.id
  key=source.key
  if(!Number.isSafeInteger(tabId)||tabId<1)throw Error('請從影片分頁工具列啟動')
  expected=u.href
  queue=[{id:current,url:expected}]
  for(let id=current+1;!source.direct&&id<=50;id++){
    if(!info.links.some(link=>{
      try{const a=route(link);return a.key===key&&a.id===id}catch{return false}
    }))break
    queue.push({id,url:u.origin+u.pathname+'?p='+id})
  }
  $('target').textContent=info.title+' ｜ '+u.origin+u.pathname+' 分頁 '+tabId+' 從第 '+current+' 集，連續可選至 '+queue.at(-1).id
  $('last').value=current
  $('when').value=nextTime(Date.now())
  $('choose').disabled=false
  $('choose').onclick=selectFolder
  show('來源已核對，請先選擇專用輸出資料夾')

}
$('arm').onclick=()=>{
  if(!destination)return show('請先選擇輸出資料夾')
  const end=Number($('last').value)
  if(!$('yes').checked||!queue.some(e=>e.id===end))return show('請確認權利與連續集號')
  let selected=queue.filter(e=>e.id<=end)
  if($('resume').checked)selected=pending(selected,completed)
  if(!selected.length)return show('所選範圍已寫入，請更新範圍或取消續跑')
  for(const id of ['choose','arm','when','last','yes','resume'])$(id).disabled=true
  schedule(io,taiwanTime($('when').value),selected,queue[0])
}
init().catch(e=>show('中止：'+e.message))
