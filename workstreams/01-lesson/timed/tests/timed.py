from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'))
    page=b.new_page()
    page.goto('http://127.0.0.1:8766/')
    page.add_script_tag(path='timed/timer.js')
    page.add_script_tag(path='timed/routes.js')
    page.add_script_tag(path='timed/folder.js')
    page.evaluate("""async () => {
      const directory=await navigator.storage.getDirectory()
      const db={}
      window.chrome.storage={local:{set:async obj=>Object.assign(db,obj)}}
      window.logs=[]
      window.v=document.querySelector('video')
      window.ctx=new AudioContext()
      window.dst=ctx.createMediaStreamDestination()
      ctx.createMediaElementSource(v).connect(dst)
      window.MediaRecorder=class extends MediaRecorder{
        start(...args){logs.push(['record',Date.now()-at]);super.start(...args)}
      }
      window.run=async mode=>{
        logs=[]
        window.at=Date.now()+(mode==='run'?1500:800)
        const io={
          show:s=>{window.statusText=s},
          watch:f=>{window.abort=f;if(['cancel','tab closed','disconnect'].includes(mode))setTimeout(()=>mode==='disconnect'?dst.stream.getAudioTracks()[0].dispatchEvent(new Event('ended')):f(mode),250)},
          cleanup(){},pause(){v.pause()},
          connect:async()=>dst.stream.clone(),
          state:()=>({paused:v.paused,ended:v.ended,time:v.currentTime}),
          play:async()=>{logs.push(['play',Date.now()-at]);await ctx.resume();await v.play();if(mode==='interrupt'&&v.src.includes('2.webm'))setTimeout(()=>abort('cancel during episode 2'),600)},
          next:()=>new Promise(r=>{v.onloadeddata=r;v.src='測試2.webm'}),
          save:async(item,blob)=>{
            const name=await persist(directory,'test',item.id,blob,()=>{})
            blob=await (await directory.getFileHandle(name)).getFile()
            logs.push(['save',Date.now()-at,item.id,blob.size,(await ctx.decodeAudioData(await blob.arrayBuffer())).getChannelData(0).some(x=>Math.abs(x)>.03)])}
        }
        if(mode==='disconnect')io.connect=async()=>dst.stream.clone().getAudioTracks().reduce((s,t)=>{setTimeout(()=>t.dispatchEvent(new Event('ended')),100);return new MediaStream([t])},null)
        const q=[{id:1,url:'one'},{id:2,url:'two'}]
        const complete=new Set()
        for(const item of q)if(await verified(directory,db['folder:test#'+item.id]))complete.add(item.id)
        window.done=schedule(io,at,mode==='resume'?pending(q,complete):q,q[0])
      }
    }""")
    for mode in ['cancel','tab closed','disconnect','interrupt','resume','run']:
        page.evaluate("()=>new Promise(r=>{v.onloadeddata=r;v.src='測試1.webm'})")
        page.evaluate("mode=>run(mode)",mode)
        page.wait_for_timeout(500)
        assert page.evaluate('logs.length===0 && v.paused && v.currentTime===0')
        page.evaluate('done')
        logs,status=page.evaluate('[logs,statusText]')
        print(mode,status,logs,flush=True)
        if mode=='run':
            assert [x[0] for x in logs]==['record','play','save']*2
            assert all(x[1]>=0 for x in logs) and logs[2][-1] and logs[5][-1]
        elif mode=='interrupt':
            assert [x[0] for x in logs]==['record','play','save','record','play'] and status.startswith('中止')
            assert page.evaluate('v.paused')
        elif mode=='resume':
            assert [x[0] for x in logs]==['record','play','save'] and logs[-1][2]==2 and logs[-1][-1]
        else:assert not logs and status.startswith('中止')
    b.close()
