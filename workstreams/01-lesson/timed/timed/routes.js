function route(href){
  const u=new URL(href)
  if(u.username||u.password)throw Error('禁止含帳密的來源')
  const local=['http://127.0.0.1:8765','http://127.0.0.1:8766'].includes(u.origin)
  let id=1,direct=false
  if(local){
    const path=decodeURIComponent(u.pathname)
    const file=/^\/測試([12])\.webm$/.exec(path)
    if(file){id=Number(file[1]);direct=true}
    else if(!['/','/index.html'].includes(path))throw Error('只可開啟 samples 首頁、index.html 或測試1／2.webm')
    if(u.hash||u.search&&(!/^\?p=[12]$/.test(u.search)||direct))throw Error('合成頁只接受 ?p=1 或 ?p=2，單檔不接受參數')
  }else{
    if(u.origin!=='https://www.bilibili.com')throw Error('來源不允許。限 127.0.0.1 的 8765、8766 或官方 www.bilibili.com HTTPS')
    if(!/^\/(?:zh-Hant\/)?video\/BV[a-zA-Z0-9]{10}\/?$/.test(u.pathname))throw Error('只接受 /video/BV… 或 /zh-Hant/video/BV…')
  }
  const parts=u.searchParams.getAll('p')
  if(parts.length>1||parts.length&&!/^([1-9]|[1-4]\d|50)$/.test(parts[0]))throw Error('分集參數必須唯一且為 1–50')
  return {id:Number(parts[0]||id),direct,key:u.origin+u.pathname}
}
function taiwanTime(value){return Date.parse(value+'+08:00')}
function nextTime(now){
  const d=new Date(now+28800000)
  d.setUTCHours(3,26,0,0)
  if(d.getTime()-28800000<=now)d.setUTCDate(d.getUTCDate()+1)
  return d.toISOString().slice(0,19)
}
function pending(selected,completed){
  const first=selected.findIndex(x=>!completed.has(x.id))
  return first<0?[]:selected.slice(first)
}
