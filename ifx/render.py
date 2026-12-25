import argparse
import json
import os
import subprocess
from pathlib import Path
import shutil
import cv2
import numpy as np
from .assets import ensure
from .director import direct
from .sound import synthesize, mix
from .film import Film
from .continuity import check_frame
from .runtime import HIDDEN,render_slot,video_encoder


def validate_pcm(pcm):
    if not len(pcm) or not np.isfinite(pcm).all():
        raise ValueError('Missing or nonfinite decoded audio')


def dialogue_levels(speech,shot):
    """Measure the mix during a dialogue interval, including any backing bed."""
    if not len(speech):
        raise ValueError('Empty dialogue interval')
    mid=(speech[:,0]+speech[:,1])*.5
    side=(speech[:,0]-speech[:,1])*.5
    spread=np.std(mid)
    if spread<.025 or np.std(side)>spread*.6:
        raise ValueError(f"Unstable dialogue image {shot}")
    rms_dbfs=10*np.log10(np.mean(mid*mid,dtype=np.float64))
    correlation=np.corrcoef(speech.T)[0,1]
    return float(rms_dbfs),float(correlation)


def audit(video,plan,exe):
    cap=cv2.VideoCapture(str(video))
    count=0
    diff=[]
    cuts={c["start"] for c in plan["cues"]}
    before=prev=None
    if abs(cap.get(cv2.CAP_PROP_FPS)-plan['fps'])>.01:
        raise ValueError('Wrong frame rate')
    while True:
        ok,frame=cap.read()
        if not ok:
            break
        if frame.shape[:2]!=(1920,1080):
            raise ValueError('Bad aspect or size')
        small=cv2.resize(frame,(135,240),interpolation=cv2.INTER_AREA)
        if small.std()<3:
            raise ValueError(f'Empty frame {count}')
        if prev is not None:
            diff.append(cv2.absdiff(small,prev).mean())
        if before is not None and count not in cuts and count-1 not in cuts and min(diff[-2:])>12:
            check_frame(count-1,diff[-2],diff[-1],cv2.absdiff(small,before).mean())
        before,prev=prev,small
        count+=1
    cap.release()
    if count!=plan['frames']:
        raise ValueError('Wrong duration')
    pcm=np.frombuffer(subprocess.check_output([exe,'-v','error','-i',str(video),'-map','0:a:0','-ar','48000',
        '-ac','2','-f','f32le','-'],creationflags=HIDDEN),'<f4').reshape(-1,2)
    validate_pcm(pcm)
    if abs(len(pcm)/48000-count/plan['fps'])>.06 or np.max(abs(pcm))>=1:
        raise ValueError('Audio duration or peak outside spec')
    levels=[]
    for c in plan['cues']:
        start=c['start']
        end=start+c['frames']
        audio=pcm[start*48000//plan['fps']:end*48000//plan['fps']]
        # Measure the spoken interval in mono, excluding musical lead-in and tail.
        first=round(.125*48000)
        speech=audio[first:first+round(c['voice_seconds']*48000)]
        levels.append(dialogue_levels(speech,c['shot']))
        if np.std(audio)<.015 or max(diff[start:end-1])<.22:
            raise ValueError(f"Silent or stationary shot {c['shot']}")
    rms,correlation=zip(*levels)
    return dict(frames=count,peak=float(np.max(abs(pcm))),seconds=count/plan['fps'],passed=True,
                dialogue_mix_rms_dbfs=[round(min(rms),2),round(max(rms),2)],
                dialogue_stereo_corr_min=round(min(correlation),4))


def render(brief,folder,master=False,plan=None):
    ensure()
    folder.mkdir(exist_ok=True,parents=True)
    exe=shutil.which('ffmpeg')
    if not exe:
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    plan=plan or direct(brief)
    local=master and os.getenv('IFX_LOCAL_ONLY')=='1'
    if local:
        from .qwen import model
        if model.cache_info().currsize:
            model().close()
            model.cache_clear()
    takes=synthesize(plan,60 if master else 30)
    (folder/'direction.json').write_text(json.dumps(plan,indent=2),encoding='utf8')
    from .finishing import captions,prepare_media
    (folder/'captions.srt').write_text(captions(plan),encoding='utf8')
    wav=folder/'mix.wav'
    mix(plan,takes,wav)
    if plan.get('cinema'):
        from .lens import Cinema
        try:
            film=Cinema(plan)
        except (OSError,ValueError) as exc:
            if not plan.get('auto_footage') or plan.get('require_media'):
                raise
            print('Footage unavailable, using the reviewed graphic edit:',type(exc).__name__)
            plan['cinema']=False
            plan['media_fallback']=True
            (folder/'direction.json').write_text(json.dumps(plan,indent=2),encoding='utf8')
            film=Film(plan,master)
    else:
        film=Film(plan,master)
    selection=folder/'plates.json'
    if selection.exists() and os.getenv('IFX_LOCAL_ONLY')=='1':
        if plan.get('cinema') or plan.get('method') or 'ledger' in plan['cues'][0]:
            raise ValueError('Use a custom brief for selected media. Preset lessons have fixed graphics.')
        film.web=prepare_media(json.loads(selection.read_text(encoding='utf8')),folder,exe,len(plan['cues'])-1)
    if plan.get('media') and not film.web:
        from .sources import load_assets
        film.web=load_assets(plan,folder,exe)
        print('Source shots loaded:',sorted(film.web),flush=True)
        if not film.web and plan.get('require_media'):
            raise ValueError('No usable source media')
    tmp=folder/'rendering.mp4'
    encoder=video_encoder(exe,master,os.getenv('IFX_LOCAL_ONLY')=='1')
    print('Encoder:',encoder[1],flush=True)
    limits=[] if local or encoder[1]=='h264_amf' else ['-maxrate',str(min(9500,int(347000*plan['fps']/plan['frames'])))+'k','-bufsize','8M']
    with subprocess.Popen([exe,'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
                '-r',str(plan['fps']),'-i','-','-i',str(wav),*encoder,
                '-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709',
                '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
                *limits,'-c:a','aac','-b:a','320k' if local else '256k','-af','loudnorm=I=-14:TP=-2:LRA=8',
                '-ar','48000','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE,creationflags=HIDDEN) as enc:
        for i in range(plan['frames']):
            if i%100==0:
                print(i,'/',plan['frames'],flush=True)
            frame=film.render(i)
            if i==plan['cues'][3]['start']+plan['fps']:
                cv2.imwrite(str(folder/'cover.jpg'),frame[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,96])
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Encoder failed')
    for asset in film.web.values():
        if hasattr(asset,'release'):
            asset.release()
    result=audit(tmp,plan,exe)
    (folder/'audit.json').write_text(json.dumps(result))
    tmp.replace(folder/'final.mp4')
    if plan.get('cut') and (os.getenv('IFX_LOCAL_ONLY')=='1' or os.getenv('IFX_CLOUD')=='1'):
        from .direction import remember
        try:
            remember(plan,plan)
        except OSError:
            print('Could not update local cut history')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--brief',default=os.getenv('PROMPT','IFX Trades Tradebook Pro'))
    parser.add_argument('--output',type=Path,default=Path('out/ifx'))
    parser.add_argument('--master',action='store_true')
    parser.add_argument('--planned',action='store_true')
    args=parser.parse_args()
    plan=json.loads((args.output/'plan.json').read_text(encoding='utf8')) if args.planned else None
    with render_slot():
        print(render(args.brief,args.output,args.master,plan))
