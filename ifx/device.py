"""Outbound-only Windows companion. Only the paired PC handles production."""
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
import requests
from .assets import ROOT


def request(url,key,action,**kwargs):
    origin=urlsplit(url)
    if origin.scheme!='https' or not origin.hostname or origin.username or origin.password or origin.path or origin.query or origin.fragment:
        raise ValueError('Invalid Worker address')
    if not re.fullmatch('[0-9a-f]{64}',key):
        raise ValueError('Invalid device key')
    headers={'X-Studio-Protocol':'2','Authorization':'Bearer '+key,**kwargs.pop('headers',{})}
    return requests.post(url+'/studio/'+action,headers=headers,allow_redirects=False,timeout=(8,200),**kwargs)


def pair():
    url,token=os.environ.pop('IFX_PAIR').strip().split('#')
    for _ in range(6):
        response=request(url,token,'pair')
        if response.status_code==200:
            key=response.json()['key']
            if re.fullmatch('[0-9a-f]{64}',key):
                print(url+'#'+key)
                return
        time.sleep(12)
    raise RuntimeError('Pairing failed. Request /pairwindows in your private bot chat.')


def mark(url,key,ident,phase,error=None):
    headers={'X-Job':ident,'X-Phase':phase}
    if error:
        headers['X-Error']=re.sub(r'[^A-Za-z0-9_.-]','_',str(error))[:80]
    response=request(url,key,'progress',headers=headers)
    if response.status_code!=200:
        raise RuntimeError('PC status update failed')


def cpu_threads():
    """Reserve capacity for the Windows desktop and respect a lower manual cap."""
    count=getattr(os,'process_cpu_count',os.cpu_count)() or 2
    available=max(1,count-max(1,count//8))
    try:
        return str(max(1,min(available,int(os.getenv('IFX_CPU_THREADS',available)))))
    except ValueError:
        return str(available)


def renderer_python():
    # pythonw has no stdin/stdout. A console interpreter with CREATE_NO_WINDOW
    # supplies streams for FFmpeg and the isolated local inference subprocess.
    exe=Path(sys.executable)
    return str(exe.with_name('python.exe') if exe.name.lower()=='pythonw.exe' else exe)


def produce(folder,brief):
    import subprocess
    from hashlib import sha256
    folder.mkdir(parents=True,exist_ok=True)
    video=folder/'final.mp4'
    stamp=folder/'approved.txt'
    fingerprint=sha256(brief.encode()).hexdigest()
    # Only retry a previously audited master of this exact request.
    if not (video.exists() and stamp.exists() and stamp.read_text()==fingerprint):
        env={k:v for k,v in os.environ.items() if k not in ('IFX_DEVICE','IFX_PAIR')}
        env.update(IFX_CPU_PLAN='1',IFX_PLAN_AI='0',IFX_LOCAL_ONLY='1',IFX_RAM_BUDGET_GB='12',
                   IFX_CPU_THREADS=cpu_threads(),IFX_QWEN_CONTEXT='8192',PROMPT='/film '+brief)
        with (folder/'studio.log').open('w',encoding='utf8') as log:
            subprocess.run([renderer_python(),'-u','-m','ifx.render','--master','--output',str(folder)],
                           creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),
                           env=env,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=24*3600)
        if not json.loads((folder/'audit.json').read_text())['passed'] or not video.is_file():
            raise RuntimeError('Audit failed')
        stamp.write_text(fingerprint)
    if video.stat().st_size<=48_500_000:
        return video
    import imageio_ffmpeg
    from .render import audit
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    share=folder/'share.mp4'
    plan=json.loads((folder/'direction.json').read_text(encoding='utf8'))
    rate=min(16500,int(365000*plan['fps']/plan['frames'])-340)
    for cap in (rate,int(rate*.8)):
        subprocess.run([exe,'-v','error','-y','-i',str(video),'-c:v','libx264','-preset','slow',
                        '-crf','16','-maxrate',str(cap)+'k','-bufsize',str(cap)+'k','-c:a','copy',
                        '-movflags','+faststart',str(share)],check=True,timeout=3600,
                        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if share.stat().st_size<=48_500_000:
            report=audit(share,plan,exe)
            (folder/'share-audit.json').write_text(json.dumps(report))
            return share
    raise ValueError('Delivery file too large')


def failure_code(folder,exc):
    # Only publish known categories. Logs can contain confidential brief text.
    try:
        with (folder/'studio.log').open('rb') as fh:
            fh.seek(max(0,fh.seek(0,2)-8192))
            tail=fh.read()
    except OSError:
        tail=b''
    for marker,reason in [(b'Changed source clip','Footage_checksum'),
                          (b'Video decode stopped','Footage_decode'),
                          (b'URLError','Asset_connection'),
                          (b'MemoryError','Low_memory'),
                          (b'Local planner unavailable', 'Run_Connect-Qwen'),
                          (b'Human narration required', 'Recording_required'),
                          (b'Incomplete human narration','Missing_voice_takes'),
                          (b'Spoken script exceeds','Script_too_long'),
                          (b'Script did not pass','Editorial_review_failed'),
                          (b'0xc000001d','Native_CPU_error')]:
        if marker in tail:
            return reason
    return type(exc).__name__


def once(url,key,notify=None):
    response=request(url,key,'next')
    if response.status_code==204:
        return 'idle'
    if response.status_code==403:
        return 'unauthorized'
    if response.status_code!=200 or len(response.content)>30000:
        raise ValueError('Invalid job response')
    job=response.json()
    ident=job['id']
    brief=job.get('brief')
    if not isinstance(ident,str) or not re.fullmatch('[0-9]{1,20}',ident):
        raise ValueError('Unexpected job ID')
    if not isinstance(brief,str) or not 1<=len(brief)<=1800:
        raise ValueError('Invalid brief')
    if sys.platform!='win32':
        raise RuntimeError('This queue requires Windows')
    folder=ROOT/'out'/'windows'/ident
    if notify:
        if (ROOT/'worker-paused').exists():
            return 'stopped'
        notify('Rendering job '+ident)
    mark(url,key,ident,'producing')
    try:
        video=produce(folder,brief)
    except Exception as exc:
        if folder.is_dir():
            with (folder/'studio.log').open('a',encoding='utf8') as log:
                print('Production stopped:',type(exc).__name__,file=log)
        mark(url,key,ident,'failed',failure_code(folder,exc))
        return 'failed '+ident
    if notify:
        notify('Uploading job '+ident)
    mark(url,key,ident,'uploading')
    with video.open('rb') as f:
        result=request(url,key,'result',data=f,headers={'Content-Type':'video/mp4','X-Job':ident})
    if result.status_code!=200:
        raise RuntimeError('Delivery pending')
    if notify:
        notify('Delivered job '+ident)
    return 'sent'


def run(notify=print):
    url,key=os.environ.pop('IFX_DEVICE').strip().split('#')
    denied=0
    paused=ROOT/'worker-paused'
    while not paused.exists():
        try:
            status=once(url,key,notify)
            denied=denied+1 if status=='unauthorized' else 0
            if denied>=3:
                notify('Pairing revoked. Reconnect in Telegram.')
                return
            if status!='sent':
                notify(status)
        except Exception as exc:
            notify('Retrying after '+type(exc).__name__)
        for _ in range(110):
            if paused.exists():
                break
            time.sleep(1)
    notify('Stopped')


if __name__=='__main__':
    pair() if '--pair' in sys.argv else run()
