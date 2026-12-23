"""Delivery checks and sidecars shared by the editor and paired worker."""
from pathlib import Path
import re
import textwrap


def review(shots):
    hook=shots[0]['line'].strip()
    if re.match(r"(?i)^(?:hey (?:guys|everyone)|welcome (?:back|to)|in today.s video|stop scrolling|did you know|let.s dive|in the world of)\b",hook):
        raise ValueError('Start with a concrete detail or dilemma, remove the stock intro')
    if any(re.search(r'(?i)\b(?:like and subscribe|follow (?:us|me) for|subscribe to (?:us|my|our))\b',s['line']) for s in shots[:-1]):
        raise ValueError('Reserve the invitation for the final logo')
    seen=set()
    for shot in shots:
        words=re.sub('[^a-z0-9]','',shot['line'].lower())
        if not words or words in seen:
            raise ValueError('Give every shot a distinct spoken idea')
        seen.add(words)


def stamp(seconds):
    minutes,ms=divmod(round(seconds*1000),60000)
    seconds,ms=divmod(ms,1000)
    return f'{minutes//60:02d}:{minutes%60:02d}:{seconds:02d},{ms:03d}'


def captions(plan):
    blocks=[]
    for i,c in enumerate(plan['cues'],1):
        start=c['start']/plan['fps']+.125
        end=min((c['start']+c['frames'])/plan['fps'],start+c['voice_seconds']+.09)
        if end<=start:
            raise ValueError('Invalid caption interval')
        line=textwrap.fill(c['line'],width=40,break_long_words=False)
        blocks.append(f'{i}\n{stamp(start)} --> {stamp(end)}\n{line}\n')
    return '\n'.join(blocks)


def prepare_media(paths,folder,exe,count):
    """Only desktop selections. Local footage is silent and frame-rate normalized."""
    import cv2
    import subprocess
    from .plates import prepare
    from .runtime import HIDDEN,cpu_threads
    if len(paths)>count:
        raise ValueError('More selected media than available shots before the logo')
    items={}
    for i,path in enumerate(paths):
        src=Path(path)
        if src.suffix.lower() not in {'.mp4','.mov','.webm'}:
            items[i]=prepare([src])[0]
            continue
        dest=folder/f'insert-{i}.mp4'
        subprocess.run([exe,'-nostdin','-loglevel','error','-y','-protocol_whitelist','file',
            '-f','matroska' if src.suffix.lower()=='.webm' else 'mov','-i',str(src.resolve(strict=True)),
            '-map','0:v:0','-an','-t','15','-vf',
            'fps=30,scale=1440:1440:force_original_aspect_ratio=decrease:force_divisible_by=2',
            '-pix_fmt','yuv420p','-c:v','libx264','-threads',cpu_threads(),'-preset','veryfast',str(dest)],
            check=True,timeout=180,creationflags=HIDDEN)
        cap=cv2.VideoCapture(str(dest))
        if not cap.isOpened() or cap.get(cv2.CAP_PROP_FRAME_COUNT)<12:
            cap.release()
            raise ValueError('A selected clip is unreadable or too short')
        items[i]=cap
    return items
