// Accept only the cooperating loopback test page. Never persist the picker preview.
async function pickFixture(){
  const stream=await navigator.mediaDevices.getDisplayMedia({
    video:{displaySurface:'browser'},audio:true,systemAudio:'exclude',surfaceSwitching:'exclude'
  })
  const [track]=stream.getVideoTracks()
  const valid=()=>{
    const handle=track.getCaptureHandle?.()
    return track.readyState==='live'&&track.getSettings().displaySurface==='browser'&&
      handle?.origin==='http://127.0.0.1:8765'&&handle.handle==='NeedleFixture'&&
      stream.getAudioTracks().some(t=>t.readyState==='live')
  }
  const close=()=>stream.getTracks().forEach(t=>t.stop())
  if(!valid()){close();throw Error('需選擇本機 NeedleFixture 分頁及分頁音訊')}
  let rec,discard
  track.oncapturehandlechange=()=>{if(rec?.state==='recording'&&!valid()){discard=true;close()}}
  return {close,start(id){
    if(!valid())throw Error('分享失效')
    const chunks=[]
    discard=false
    rec=new MediaRecorder(stream,{mimeType:'video/webm'})
    rec.ondataavailable=e=>chunks.push(e.data)
    rec.start(500)
    return ()=>new Promise((resolve,reject)=>{
      if(discard||!valid())return reject(Error('分享已中斷'))
      rec.onstop=()=>{
        const a=document.createElement('a')
        a.href=URL.createObjectURL(new Blob(chunks,{type:'video/webm'}))
        a.download='PN-'+id+'.webm'
        a.click()
        setTimeout(()=>URL.revokeObjectURL(a.href),30000)
        resolve()
      }
      rec.stop()
    })
  }}
}
