"""Public HTTPS evidence and shot selection. No browser sessions or active page scripts."""
from html.parser import HTMLParser
import ipaddress
import re
import socket
from urllib.parse import urlsplit,urljoin,quote,unquote
from time import monotonic


def address(url):
    if not isinstance(url,str) or len(url)>1600 or re.search(r'[\x00-\x20\\]',url):
        raise ValueError('Invalid address')
    p=urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username is not None or p.port not in (443,None):
        raise ValueError('Use a public HTTPS page')
    ips=[ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)]
    if not ips or any(not x.is_global or x.is_multicast or x.version==6 and (x.ipv4_mapped or x.sixtofour or x.teredo) for x in ips):
        raise ValueError('Public destinations only')
    return p,str(ips[0])


def fetch(url,limit,deadline):
    import urllib3
    for _ in range(4):
        p,ip=address(url)
        host=p.hostname.encode('idna').decode()
        pool=urllib3.HTTPSConnectionPool(ip,server_hostname=host,assert_hostname=host,cert_reqs='CERT_REQUIRED')
        try:
            if monotonic()>deadline:
                raise TimeoutError()
            path=quote(p.path or '/',safe='/%:@-._~')+('?'+p.query if p.query else '')
            r=pool.urlopen('GET',path,headers={'Host':host,'User-Agent':'IFXStudio/1.0','Accept-Encoding':'identity'},
                           retries=False,redirect=False,preload_content=False,timeout=urllib3.Timeout(connect=5,read=9))
            try:
                if r.status in (301,302,303,307,308):
                    url=urljoin(url,r.headers['Location'])
                    continue
                if r.status!=200 or r.headers.get('Content-Encoding','identity')!='identity':
                    raise ValueError('Unavailable source')
                buf=bytearray()
                for chunk in r.stream(65536,decode_content=False):
                    if len(buf)+len(chunk)>limit or monotonic()>deadline:
                        raise ValueError('Source exceeds budget')
                    buf.extend(chunk)
                return bytes(buf),url
            finally:
                r.close()
        finally:
            pool.close()
    raise ValueError('Too many redirects')


class Page(HTMLParser):
    def __init__(self,url):
        super().__init__()
        self.url=url
        self.media=[]
        self.copy=[]
        self.title=''
        self.tag=''
        self.skip=0

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style','nav','footer','noscript'):
            self.skip+=1
        if self.skip:
            return
        if tag in ('title','p','h1','h2','li'):
            self.tag=tag
        key=a.get('property') or a.get('name')
        if key in ('og:title','description','og:description') and a.get('content'):
            self.copy.append(a['content'])
        if tag in ('img','video','source') or key in ('og:image','og:video','og:video:url'):
            src=a.get('data-src') or a.get('src') or a.get('content')
            if not src or len(self.media)>=180:
                return
            link=urljoin(self.url,src)
            name=unquote(urlsplit(link).path.split('/')[-1])
            if re.search(r'[/]embed[/]|[?&](?:w|h)=\d{1,2}\b|[?&](?:w|h)=1\d\d\b',link):
                return
            desc=(a.get('alt') or a.get('title') or '')[:220]+' '+name
            if not link.startswith('https://') or len(link)>1000 or re.search(r'logo|avatar|tracking|pixel|sprite|favicon|\.svg|icon[-.]',desc,re.I):
                return
            self.media.append((link,desc,key in ('og:image','og:video','og:video:url'),
                               name.lower().endswith(('.mp4','.webm')) or tag=='video'))

    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','noscript'):
            self.skip=max(0,self.skip-1)
        if tag==self.tag:
            self.tag=''

    def handle_data(self,text):
        if self.skip or not self.tag:
            return
        if self.tag in ('title','h1') and not self.title:
            self.title=text.strip()[:140]
        if len(self.copy)<300 and len(text.strip())>32 and self.tag!='li':
            self.copy.append(text.strip()[:450])


def words(text):
    return set(re.findall(r'[a-z0-9]{4,}',text.lower()))-set('that this with from about their have when more what these into image https'.split())


def inspect_page(url):
    raw,final=fetch(url,3000000,monotonic()+22)
    page=Page(final)
    page.feed(raw.decode('utf8','replace'))
    return page


def match(page,cues):
    chosen={}
    seen=set()
    for i,c in enumerate(cues[:-1]):
        terms=words(c['line']+' '+c['first']+' '+c['hero'])
        options=[]
        for link,desc,featured,video in page.media:
            path=urlsplit(link).path
            if path in seen:
                continue
            tokens=words(desc)
            score=5*len(tokens&terms)+12*len(words(c['hero']+' '+c['first'])&tokens)+int(featured and i==0)*35
            if score>0:
                options.append((score+video,link,video))
        if options:
            _,url,video=max(options)
            chosen[str(i)]=[url,video]
            seen.add(urlsplit(url).path)
        if len(chosen)==7:
            break
    return chosen


def load_assets(plan,folder,exe):
    from PIL import Image,ImageOps
    from io import BytesIO
    import subprocess
    from .runtime import HIDDEN,cpu_threads
    import cv2
    result={}
    end=monotonic()+85
    for key,(url,video) in plan.get('media',{}).items():
        try:
            raw,_=fetch(url,24000000 if video else 9000000,end)
            if video:
                if raw[4:8]!=b'ftyp' and raw[:4]!=b'\x1aE\xdf\xa3':
                    continue
                src=folder/('source-'+str(int(key))+'.bin')
                src.write_bytes(raw)
                dest=src.with_suffix('.mp4')
                subprocess.run([exe,'-v','error','-nostdin','-y','-protocol_whitelist','file',
                    '-f','mov' if raw[4:8]==b'ftyp' else 'matroska','-i',str(src),'-an','-t','8',
                    '-vf','fps=30,scale=1920:1920:force_original_aspect_ratio=decrease:force_divisible_by=2',
                    '-c:v','libx264','-threads',cpu_threads(),'-preset','veryfast','-pix_fmt','yuv420p',str(dest)],
                    timeout=75,check=True,creationflags=HIDDEN)
                cap=cv2.VideoCapture(str(dest))
                if cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT)>10:
                    result[int(key)]=cap
            else:
                with Image.open(BytesIO(raw)) as im:
                    if im.width*im.height>24000000 or min(im.size)<220:
                        continue
                    im.thumbnail((1500,1500))
                    result[int(key)]=ImageOps.exif_transpose(im).convert('RGB')
        except Exception as error:
            print('Media skipped',key,type(error).__name__)
    return result


def show(film,d,c,t,i,n,layer):
    from PIL import Image,ImageOps
    import cv2
    from .art import label,WHITE
    item=film.web[n]
    if isinstance(item,Image.Image):
        pic=item
    else:
        if i==c['start']:
            item.set(cv2.CAP_PROP_POS_FRAMES,0)
        if i==c['start'] or (i-c['start'])%max(1,film.plan['fps']//30)==0:
            ok,bgr=item.read()
            if not ok:
                # Short clips hold on their final frame, never another shot's image.
                if i==c['start']:
                    raise ValueError('Source video could not decode')
            else:
                film.last_video=Image.fromarray(bgr[:,:,::-1])
        pic=film.last_video
    if film.plan.get('cut') and (n%2==0 or not isinstance(item,Image.Image)):
        from .sequence import plate
        return plate(layer,d,pic,c,t,film.accent)
    u=t*t*(3-2*t)
    w,h=pic.size
    wide=w>h*1.15
    ratio=1.65 if wide else .87
    canvas=Image.new('RGB',(990,600 if wide else 1138),'#111115')
    obj=ImageOps.contain(pic,canvas.size)
    canvas.paste(obj,((canvas.width-obj.width)//2,(canvas.height-obj.height)//2))
    name='plate'+str(n)
    if name not in film.stage.maps or not isinstance(item,Image.Image):
        film.stage.texture(name,canvas)
    sign=(-1)**n
    width=(860 if wide else 706)*(1+.056*u)
    film.stage.draw('ticket' if wide else 'screen',name,514,965,0,width,width/ratio,33,
        (6-9*u,sign*(16-25*u),sign*(2-4*u)),2*t-1,film.tint)
    label(d,(512,338),c['first'],87,WHITE,710,'mm',855)
    label(d,(512,448),c['second'],84,film.accent,680,'mm',855)
    label(d,(512,1480),c['hero'],99,WHITE,720,'mm',835)


def lookup(topic):
    import json
    base='https://en.wikipedia.org'
    data,_=fetch(base+'/w/api.php?action=opensearch&limit=1&format=json&search='+quote(topic),100000,monotonic()+12)
    rows=json.loads(data)
    if rows[3] and words(topic)&words(rows[1][0]) and rows[3][0].startswith(base+'/wiki/'):
        return inspect_page(rows[3][0])
