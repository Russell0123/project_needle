const sleep=ms=>new Promise(r=>setTimeout(r,ms))
async function schedule(io,at,queue,initial=queue[0]){
  let stream,rec,reason='',playing=false,closed=false
  const abort=why=>{
    if(closed||reason)return
    reason=why
    io.show('中止：'+why)
    if(rec?.state==='recording')rec.stop()
    stream?.getTracks().forEach(t=>t.stop())
    if(playing)io.pause()
  }
  io.watch(abort)
  function check(){
    if(reason)throw Error(reason)
    if(stream&&stream.getAudioTracks()[0]?.readyState!=='live')throw Error('音訊連線失效')
  }
  try{
    if(!(at>Date.now())||!queue.length)throw Error('請指定未來日期與集數')
    stream=await io.connect()
    check()
    stream.getAudioTracks()[0].onended=()=>abort('授權或音訊已中斷')
    if(Date.now()>=at)throw Error('授權太晚')
    do{
      check()
      const state=await io.state(initial)
      if(!state?.paused||state.ended)throw Error('待命時影片須保持暫停')
      check()
      io.show('已授權，尚未錄製。預定 '+new Date(at).toLocaleString('zh-TW',{timeZone:'Asia/Taipei'})+' 台灣時間')
      await sleep(Math.min(400,Math.max(0,at-Date.now())))
    }while(Date.now()<at)
    if(Date.now()-at>10000)throw Error('錯過排程，請檢查休眠')
    for(const [n,item] of queue.entries()){
      check()
      if(n||item.url!==initial.url)await io.next(item)
      check()
      if(!(await io.state(item))?.paused)throw Error('目標未暫停')
      check()
      const chunks=[]
      rec=new MediaRecorder(stream,{mimeType:'audio/webm;codecs=opus'})
      rec.ondataavailable=e=>{if(!reason&&e.data.size)chunks.push(e.data)}
      rec.onerror=()=>abort('錄製錯誤')
      const done=new Promise(resolve=>rec.onstop=resolve)
      if(Date.now()<at)throw Error('時鐘變動')
      rec.start(1000)
      playing=true
      io.show('錄製中，第 '+item.id+' 集')
      await io.play(item)
      let last=-1,changed=Date.now()
      for(;;){
        check()
        const s=await io.state(item)
        if(s.ended)break
        if(s.time!==last){changed=Date.now();last=s.time}
        if(Date.now()-changed>20000)throw Error('播放停滯')
        await sleep(150)
      }
      check()
      rec.stop()
      await done
      check()
      playing=false
      if(!chunks.length)throw Error('空錄音')
      await io.save(item,new Blob(chunks,{type:'audio/webm'}))
    }
    check()
    io.show('寫入並回讀完成，請核對每集時長和音訊')
  }catch(e){abort(e.message)}
  finally{closed=true;stream?.getTracks().forEach(t=>t.stop());io.cleanup()}
}
