"""Free public signals and private, per-account edit decisions. No remote inference."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import monotonic
from xml.etree import ElementTree
import csv
import hashlib
import json
import math
import re
import secrets
from .assets import ROOT
from .sources import words

CUTS={
    'friction':('Open inside a failing task in the viewer’s own words. Show one constraint, then show what survives it.',124,'#ff8662'),
    'macro':('Start on one surprising detail. Pull back to reveal its owner. Teach one action per shot.',102,'#ffc078'),
    'clock':('Start just before a decision. Build anticipation with a question, then release it with a visible consequence. No invented deadlines.',132,'#70ecd4'),
    'handoff':('Start on the desired outcome. Trace one real input through a tool to a concrete output. Close on how to check it.',116,'#c5a5ff'),
    'montage':('Open with a fast contrast in short words. Slow down to prove a single claim. End with a useful action.',144,'#bbec75')
}
TRENDS='https://trends.google.com/trending/rss?geo=IN'
WIRE='https://ifxtrades-api.onrender.com/api/news'
IGNORE=words('reel video explanation explain make create use please cinematic energy woman voice female male seconds about trades trading tutorial beginner punchy short')


def current(raw,source,now):
    if source==TRENDS:
        if b'<!DOCTYPE' in raw.upper():
            return
        for item in ElementTree.fromstring(raw).findall('./channel/item')[:40]:
            try:
                date=parsedate_to_datetime(item.findtext('pubDate',''))
                if 0<=(now-date).total_seconds()<36*3600:
                    yield item.findtext('title','')
            except (ValueError,TypeError,OverflowError):
                continue
    else:
        for row in json.loads(raw)['news'][:60]:
            try:
                date=datetime.fromisoformat(row['timestamp'].replace('Z','+00:00'))
                if 0<=(now-date).total_seconds()<36*3600:
                    yield row['headline']
            except (KeyError,TypeError,ValueError,AttributeError):
                continue


def read_feed(source):
    # Only these fixed hosts may use the OS proxy. User URLs stay on the pinned path.
    import requests
    if source not in (TRENDS,WIRE):
        raise ValueError('Unknown feed')
    deadline=monotonic()+15
    with requests.get(source,timeout=(5,9),stream=True,allow_redirects=False) as response:
        if response.status_code!=200:
            raise ValueError('Unavailable feed')
        data=bytearray()
        for chunk in response.iter_content(32000):
            if len(data)+len(chunk)>1500000 or monotonic()>deadline:
                raise ValueError('Oversized feed')
            data.extend(chunk)
        return bytes(data)


def research(subject):
    # Send no brief, account data, or search query to either feed.
    now=datetime.now(timezone.utc)
    terms=words(subject)-IGNORE
    out={'checked':now.isoformat(),'sources':{}}
    for source in (TRENDS,WIRE):
        try:
            raw=read_feed(source)
            options=[x[:145] for x in current(raw,source,now) if isinstance(x,str)]
            matches=[x for x in options if terms & words(x)]
            out['sources'][source]=dict(fresh=len(options),matched=matches[:3])
        except Exception as error:
            out['sources'][source]=dict(error=type(error).__name__)
    return out


def scores(path):
    """Simple selection prior, not a prediction of reach."""
    totals={}
    if path.is_file():
        with path.open(encoding='utf-8-sig',newline='') as handle:
            for row in csv.DictReader(handle):
                try:
                    style=row['cut'].strip().lower()
                    reach,watch,length,shares,saves=[float(row[k]) for k in
                        ('reach','avg_watch_s','length_s','shares','saves')]
                    if style not in CUTS or not all(math.isfinite(x) and x>=0 for x in
                            (reach,watch,length,shares,saves)) or reach<200 or length<1:
                        continue
                    score=.6*min(watch/length,1)+.4*min(10*(shares+saves)/reach,1)
                    totals.setdefault(style,[]).append(score)
                except (KeyError,TypeError,ValueError,AttributeError):
                    continue
    return {k:round(sum(v)/len(v),4) for k,v in totals.items() if len(v)>=2}


def choose(text,root=ROOT):
    requested=re.search(r'\bcut=(clock|macro|montage|handoff|friction)\b',text,re.I)
    subject=re.sub(r'\b(?:cut=\w+|research=off|search=(?:on|off))\b','',text,flags=re.I).strip()
    private='research=off' in text.lower()
    signals={} if private else research(subject)
    hits=sum(len(s.get('matched',[])) for s in signals.get('sources',{}).values())
    try:
        weights=scores(root/'insights.csv')
    except (OSError,UnicodeError,csv.Error):
        weights={}
    history=root/'out'/'edits.jsonl'
    history.parent.mkdir(exist_ok=True,parents=True)
    recent=[]
    if history.exists():
        for row in history.read_text(encoding='utf8',errors='replace').splitlines()[-20:]:
            try:
                data=json.loads(row)
                if data['cut'] in CUTS:
                    recent.append(data)
            except (KeyError,TypeError,ValueError):
                continue
    fav='clock' if re.search(r'\b(time|deadline|open|session|when|speed)\b',subject,re.I) else (
        'macro' if re.search(r'\b(mobile|phone|detail|camera|watch)\b',subject,re.I) else
        'handoff' if 'https://' in subject else 'friction' if hits else 'montage')
    eligible=set(CUTS)-{x['cut'] for x in recent[-2:]}
    cut=requested[1].lower() if requested else max(eligible,key=lambda k:
        weights.get(k,.35)+.23*(fav==k)+secrets.randbelow(30)/100)
    direction=CUTS[cut][0]+(' A related public topic is active. Address its practical stakes without claiming breaking news.' if hits else '')
    # Vary the structure independently from the palette or voice.
    structures={'macro':'Show one physical clue, then reconstruct the decision that produced it.',
        'clock':'Tell the events in reverse order. Reveal the first mistake last.',
        'handoff':'Demonstrate a real task. Make each spoken phrase correspond to one visible action.',
        'friction':'Use an inner monologue. Interrupt it with the question a friend would ask.',
        'montage':'Contrast two decisions. Repeat one phrase once with a different ending.'}
    direction+=' '+structures[cut]
    return dict(cut=cut,bpm=CUTS[cut][1],research=signals,prior=weights,angle=direction),subject,recent


def remember(decision,plan,root=ROOT):
    # Store only identifiers and a fingerprint of the spoken hook.
    value=dict(cut=decision['cut'],hook=hook_key(plan['cues'][0]['line']))
    for key in ('blocking','edition'):
        if key in plan:value[key]=plan[key]
    with (root/'out'/'edits.jsonl').open('a',encoding='utf8') as out:
        print(json.dumps(value),file=out)


def hook_key(line):
    return hashlib.sha256(' '.join(re.findall('[a-z0-9]+',line.lower())).encode()).hexdigest()
