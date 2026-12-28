import sys,hashlib,json,wave
from pathlib import Path
name=sys.argv[1]
p=Path('decoded.wav')
out={'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
if name=='base':
    from faster_whisper import WhisperModel
    m=WhisperModel(sys.argv[2],device='cpu',compute_type='int8',cpu_threads=2,local_files_only=True)
    seg,_=m.transcribe(str(p),language='zh',beam_size=1)
    out['segments']=[dict(start=s.start,end=s.end,text=s.text) for s in seg]
    out['text']=''.join(x['text'] for x in out['segments'])
else:
    import numpy as np,sherpa_onnx as so
    m=so.OfflineRecognizer.from_sense_voice(model=sys.argv[2],tokens=sys.argv[3],language='zh',use_itn=False,num_threads=2)
    s=m.create_stream()
    with wave.open(str(p)) as w:
        s.accept_waveform(w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float32)/32768)
    m.decode_stream(s)
    out.update(text=s.result.text,tokens=s.result.tokens,timestamps=s.result.timestamps)
Path(name+'.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(out)
