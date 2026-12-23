"""Cold-open documentary editing, using a curated, checksum-verified clip list."""
import hashlib
import json
import secrets
import tempfile
from pathlib import Path
from urllib.request import Request,urlopen
from .assets import CACHE

# The brief never supplies a file path, a media URL, or an FFmpeg option.
STORY=[
 ('Look at the order you just opened.', 'Look at your','next order.','eyes','question'),
 ('Would you take it after a win?', 'After a','win?','clock','word'),
 ('You just got stopped out.', 'Position closed','Stop hit','keys','alert'),
 ("And you're already opening another ticket.", 'New order','Review entry','hands','order'),
 ('Same chart. Same price.', 'Same chart.','Same price.','eyes','echo'),
 ("So what's changed?", 'What changed?', '', 'city','silence'),
 ('You want your money back.', 'Get it','back.','keys','strike'),
 ('Before you click, finish this sentence.', 'Before you click', '', 'coffee','pause'),
 ("I'm taking this trade because...", 'I’m taking this trade','because…','note','type'),
 ('If all you can write is, "I need to get even,"','I need to get even.', '', 'note','delete'),
 ("there's your answer.", 'No setup.', 'Just a feeling.', 'eyes','resolve'),
 ('Save that question for tomorrow.', 'After a win?', 'Save the question', 'city','sign')]
POOLS={'eyes':['7578640'],'hands':['5684420','4496268'],'keys':['4496268','5684420'],
       'city':['4531753'],'clock':['7033786','856199'],'note':['8554164','6781906'],
       'coffee':['7118064']}
OPENINGS=[
 (0,1), (2,3,0,1), (5,2,3,0,1), (4,5,2,3,0,1)]
# Each alternate cut has its own narrative progression, decision and closing line.
ALTERNATES=[
 [(2,'The stop just hit.', 'Stopped out.', 'Position closed'),
  (3,'Your next order is already on the screen.', 'New order', 'Draft'),
  (7,'Hold on.', 'One second.', ''),
  (5,'What got you here?', 'Why this trade?', ''),
  (8,'Write the reason down before you touch the mouse.', 'Reason for entry', 'Type here…'),
  (9,'If you wrote, "I want my money back,"', 'I want my money back.', ''),
  (10,'you found the feeling. Where’s the setup?', 'A feeling.', 'Where’s the setup?'),
  (11,'Keep that line in your journal.', 'Reason for entry', 'Keep this prompt')],
 [(5,'What changed in the last ten seconds?', 'What changed?', ''),
  (4,'The chart looks exactly the same.', 'Same price.', 'Same chart.'),
  (2,'But you just took a loss.', 'Last trade', 'Closed'),
  (0,'Now that same entry looks irresistible.', 'Why does it look', 'so good now?'),
  (6,'You can almost feel yourself getting even.', 'Get it', 'back.'),
  (7,'Try one question.', 'Ask yourself', ''),
  (10,'Would I take this trade after a win?', 'After a win,', 'would I still enter?'),
  (11,'Save that question for your next session.', 'Save this question', 'IFX Trades')],
 [(8,'Open your journal for a second.', 'Trade journal', 'Today’s entry'),
  (9,'Under reason for entry, write, "I need to get even."', 'I need to get even.', ''),
  (5,'Sounds different on paper, doesn’t it?', 'Sounds different?', ''),
  (3,'On an order ticket it just looks like another click.', 'Order ticket', 'Draft'),
  (7,'Give yourself a moment.', 'One breath.', ''),
  (10,'Can you name the setup without mentioning the loss?', 'What’s the setup?', 'Leave out the loss.'),
  (11,'Try it on paper first.', 'Before the click', 'Try it on paper')]]
def story(edition=0):
    order=list(OPENINGS[edition%len(OPENINGS)])
    order+=[i for i in range(len(STORY)) if i not in order]
    rows=([(i,*STORY[i][:3]) for i in order] if edition%4==0 else ALTERNATES[edition%4-1])
    cues=[]
    for j,(i,line,a,b) in enumerate(rows):
        line=line.replace('’',"'")
        subject,effect=STORY[i][3:]
        cues.append(dict(shot='night'+str(i),line=line,first=a,second=b,hero='IFX',subject=subject,
            style=effect,visual='brand' if i==11 else 'ticket' if i in (2,3) else 'focus',
            voice='af_bella',minimum=1.15,speed=1.,role='hook' if not j else 'close' if i==11 else 'payoff' if i==10 else 'proof'))
    return dict(kind='custom',title='The next click',cinema=True,cues=cues,target=35,
                performance='female',tone='warm',tight=True,palette='silver',cut='macro',bpm=88)

def schedule(plan,seed=None):
    import random
    seed=secrets.randbits(32) if seed is None else seed
    rng=random.Random(seed)
    plan['edit_seed']=seed
    used={}
    seen=set()
    alternatives={'eyes':['7580430','7033786','856199'],'hands':['12893577'],
                  'keys':['12893577'],'city':['7580430','856199','7033786'],'note':['5684420'],
                  'clock':['4531753'],'coffee':['6781906']}
    for i,c in enumerate(plan['cues']):
        subject=c['subject']
        options=POOLS[subject]
        previous=used.get(subject)
        last=plan['cues'][i-1]['clip'] if i else None
        choices=([s for s in options if s not in seen] or
                 [s for s in alternatives[subject] if s not in seen] or
                 [s for s in options+alternatives[subject] if s!=last and s!=previous])
        c['clip']=rng.choice(choices or [s for s in options+alternatives[subject] if s!=last])
        seen.add(c['clip'])
        used[subject]=c['clip']
        c['offset']=rng.uniform(.02,.22) if not previous else rng.uniform(.41,.63)
        c['travel']=rng.choice([-1,1])
    return plan

def source(key):
    from .stock import CLIPS
    url,digest=CLIPS[key]
    folder=CACHE/'reel-media'
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/(key+'.mp4')
    if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest()==digest:
        return file
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        tmp=Path(f.name)
    try:
        with urlopen(Request(url,headers={'User-Agent':'IFX Studio/1.0'}),timeout=90) as remote:
            data=remote.read(35000001)
        if len(data)>35000000 or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError('Changed source clip '+key+'. Check the footage manifest.')
        tmp.write_bytes(data)
        tmp.replace(file)
    finally:
        tmp.unlink(missing_ok=True)
    return file

def direct_cut(plan,recent,seed=None):
    """Choose subject, on-screen density and position per line, avoiding repeated compositions."""
    import random,re
    rng=random.Random(seed)
    patterns=[
        ('note',r'write|journal|diary|plan|note|record|logbook|reason'),
        ('clock',r'time|hour|minute|second|wait|pause|late|rush'),
        ('keys',r'click|press|ticket|order|exit|entry|enter|close'),
        ('eyes',r'chart|see|think|loss|regret|fear|price|risk|profit'),
        ('coffee',r'morning|break|breathe|walk|calm|relax'),
        ('city',r'night|session|market|london|york|tokyo')]
    last=None
    for i,c in enumerate(plan['cues']):
        words=' '.join(c[k] for k in ['first','second','line']).lower()
        choices=[s for s,r in patterns if re.search(r'\b(?:'+r+r')\w*',words) and s!=last]
        c['subject']=last=rng.choice(choices or [s for s in ('hands','eyes','city','keys') if s!=last])
    old={e.get('blocking') for e in recent[-12:]}
    for _ in range(40):
        prev=None
        sequence=[]
        for c in plan['cues'][:-1]:
            modes=['lower','centre','upper']
            if c['subject'] in ('keys','note','hands'):modes+=['aside']
            if c['subject']=='eyes':modes+=['lower']
            prev=rng.choice([x for x in modes if x!=prev])
            sequence.append(prev)
        signature=hashlib.sha256(str(sequence).encode()).hexdigest()[:12]
        if signature not in old:break
    for c,style in zip(plan['cues'],sequence+['sign']):
        c['style']=style
    plan.update(cinema=True,blocking=signature,auto_footage=True)
    return schedule(plan,rng.getrandbits(32))
