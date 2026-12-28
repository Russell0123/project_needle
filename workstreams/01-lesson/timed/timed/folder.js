let destination=null
const mode={mode:'readwrite'}
async function permitted(dir){
  if(await dir.queryPermission(mode)!=='granted')throw Error('資料夾寫入權限已失效')
}
async function hash(blob){
  const bytes=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())
  return Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('')
}
async function verified(dir,record){
  if(!record?.filename)return false
  try{
    const f=await (await dir.getFileHandle(record.filename)).getFile()
    return f.size===record.size&&record.size>0&&await hash(f)===record.digest
  }catch(e){if(e.name==='NotFoundError')return false;throw e}
}
async function persist(dir,series,id,blob,check){
  check()
  await permitted(dir)
  if(!blob.size)throw Error('空錄音')
  const filename='Needle-Audio-'+id+' ('+crypto.getRandomValues(new BigUint64Array(1))[0]+').webm'
  const record={filename,size:blob.size,digest:await hash(blob)}
  try{
    await dir.getFileHandle(filename)
    throw Error('檔名衝突，拒絕覆寫')
  }catch(e){if(e.name!=='NotFoundError')throw e}
  check()
  const handle=await dir.getFileHandle(filename,{create:true})
  if((await handle.getFile()).size)throw Error('目標已存在')
  const writer=await handle.createWritable({mode:'exclusive'})
  try{
    check()
    await writer.write(blob)
    check()
    await writer.close()
  }catch(e){await writer.abort().catch(()=>{});throw e}
  check()
  if(!await verified(dir,record))throw Error('回讀檢查失敗')
  check()
  const k='folder:'+series+'#'+id
  await chrome.storage.local.set({[k]:record})
  return filename
}
async function selectFolder(){
  if(!window.showDirectoryPicker)return show('此環境不支援選擇資料夾，請改用另存版並人工確認')
  $('arm').disabled=$('choose').disabled=true
  destination=null
  completed.clear()
  $('resume').checked=false
  $('resume').disabled=true
  $('progress').textContent=''
  try{
    const dir=await window.showDirectoryPicker(mode)
    await permitted(dir)
    for(const item of queue){
      const k='folder:'+key+'#'+item.id
      if(await verified(dir,(await chrome.storage.local.get(k))[k]))completed.add(item.id)
    }
    destination=dir
    $('progress').textContent=dir.name+' 已核對集號：'+([...completed].join(',')||'無')
    $('resume').disabled=!completed.has(current)
    $('arm').disabled=false
    show('已選資料夾，尚未擷取。請核對時間和範圍')
  }catch(e){show('未選定可寫資料夾：'+e.message)}
  finally{$('choose').disabled=false}
}

