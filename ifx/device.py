"""Outbound-only Windows companion. Jobs are small typed scene plans, not scripts."""
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
import requests
from .assets import ROOT
from .prepare import unpack


def request(url,key,action,**kwargs):
    origin=urlsplit(url)
    if origin.scheme!='https' or not origin.hostname or origin.username or origin.password or origin.path or origin.query or origin.fragment:
        raise ValueError('Invalid Worker address')
    if not re.fullmatch('[0-9a-f]{64}',key):
        raise ValueError('Invalid device key')
    headers={'Authorization':'Bearer '+key,**kwargs.pop('headers',{})}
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


def once(url,key):
    response=request(url,key,'next')
    if response.status_code==204:
        return 'idle'
    if response.status_code==403:
        return 'unauthorized'
    if response.status_code!=200 or len(response.content)>30000:
        raise ValueError('Invalid job response')
    job=response.json()
    ident=job['id']
    if not isinstance(ident,str) or not re.fullmatch('[0-9]{1,24}',ident):
        raise ValueError('Unexpected job ID')
    folder=ROOT/'out'/'windows'/ident
    plan=unpack(job['plan'])
    video=folder/'final.mp4'
    if not video.exists():
        from .render import render
        render('',folder,True,plan)
    if not json.loads((folder/'audit.json').read_text())['passed']:
        raise RuntimeError('Audit failed')
    if video.stat().st_size>48_500_000:
        # Keep the pristine local file, send a size-bounded copy through Telegram.
        import imageio_ffmpeg
        import subprocess
        share=folder/'share.mp4'
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-i',str(video),'-c:v','libx264',
                        '-preset','medium','-crf','20','-maxrate','4800k','-bufsize','5M','-c:a','copy',
                        '-movflags','+faststart',str(share)],check=True)
        video=share
    with video.open('rb') as f:
        result=request(url,key,'result',data=f,headers={'Content-Type':'video/mp4','X-Job':ident})
    if result.status_code!=200:
        raise RuntimeError('Delivery pending')
    return 'sent'


def run():
    url,key=os.environ.pop('IFX_DEVICE').strip().split('#')
    denied=0
    while True:
        try:
            status=once(url,key)
            denied=denied+1 if status=='unauthorized' else 0
            if denied>=3:
                print('Pairing revoked. Exiting.',flush=True)
                return
            print(time.strftime('%H:%M:%S'),status,flush=True)
        except Exception as exc:
            print(time.strftime('%H:%M:%S'),'retrying',type(exc).__name__,flush=True)
        time.sleep(110)


if __name__=='__main__':
    pair() if '--pair' in sys.argv else run()
