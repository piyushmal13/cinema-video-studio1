"""Connect a brief, source evidence, delivery format and performance direction."""
import re
import secrets
import os
from .sources import inspect_page,match,words
from .brief import plan_brief

ANGLES=('Open on the surprising result and rewind to its cause.',
        'Challenge a common assumption with a question and a visible test.',
        'Begin with a tiny detail. Reveal what it changes at full scale.',
        'Show two plausible choices and resolve the difference with evidence.')


def edit(text,ask=None):
    stock=bool(re.search(r'(?i)\bfootage=stock\b',text)) and 'footage=off' not in text.lower()
    text=re.sub(r'(?i)\bfootage=(stock|off)\b','',text).strip()
    def finish(p):
        if not stock:
            p['motion_only']=True
        return p
    example=re.sub(r'(?i)\b(?:voice=(?:male|female|duet)|research=off|tone=warm)\b','',text).strip().casefold()
    if example in ('tradebook promo','tradebook pro promo','tradebook ad'):
        from .product import plan
        from .direction import choose
        _,_,recent=choose('tradebook research=off')
        return finish(plan(recent,'male' if 'voice=male' in text.lower() else 'duet' if 'voice=duet' in text.lower() else 'female'))
    if example in ('next click','the next click'):
        from .night import schedule,story
        from .direction import choose
        _,_,recent=choose('next click research=off')
        last=next((x['edition'] for x in reversed(recent) if type(x.get('edition')) is int),-1)
        edition=(last+1)%4
        p=story(edition)
        p.update(edition=edition)
        p['performance']='male' if 'voice=male' in text.lower() else 'duet' if 'voice=duet' in text.lower() else 'female'
        return finish(schedule(p,191 if last==-1 else None))
    url=re.search(r'https://[^\s<>"]+',text)
    voice=re.search(r'\b(?:voice\s*=\s*)?(female|male|duet|woman|man|two voices)\b',text,re.I)
    profile={'woman':'female','man':'male','two voices':'duet'}.get(voice[1].lower(),voice[1].lower()) if voice else 'male'
    tone='warm' if re.search(r'\b(warm|calm|gentle)\b',text,re.I) else 'energy' if re.search(r'\b(energetic|fast|punchy|energy)\b',text,re.I) else 'natural'
    brief=re.sub(r'\b(?:voice=(?:female|male|duet)|tone=(?:warm|energy|natural))\b','',text,flags=re.I).strip()
    local=(os.getenv('IFX_LOCAL_ONLY')=='1' or os.getenv('IFX_CLOUD')=='1')
    from .direction import WORLDS, classify_world
    if local:
        from .direction import choose
        decision,brief,recent=choose(brief)
    else:
        # Cloud renders do not run the local trend/history loop, but keep the
        # same topic-specific visual and audio grammar.
        world=classify_world(brief)
        decision=dict(world=world,bpm=WORLDS[world]['bpm'],world_color=WORLDS[world]['color'])
    page=None
    if url:
        target=url[0].rstrip('.,);')
        page=inspect_page(target)
        if not page.title and not page.copy:
            raise ValueError('No readable article. Send a public page or a written brief.')
        brief=brief.replace(url[0],'').strip() or 'Explain the main idea of this page.'
    evidence=''
    if page:
        evidence=(page.title+'\n'+' '.join(dict.fromkeys(page.copy)))[:1450]
    angle=decision['angle'] if local else secrets.choice(ANGLES)
    if local and re.search(r'\b(product|launch|promo|advert|ad|app demo|marketing|commercial|advertisement)\b',brief,re.I):
        from .product import approach,APPROACHES
        style=decision['product_style']='device' if re.search(r'\b(phone|smartphone|iphone|android|handset)\b',brief,re.I) else approach(recent)
        decision.update(world='product',world_color=WORLDS['product']['color'],bpm=WORLDS['product']['bpm'])
        angle=APPROACHES[style]+' Demonstrate one visible action and its consequence. Match each caption to a different step. End with one invitation. Never invent features or metrics.'
        decision['angle']=angle
    plan=plan_brief(brief,ask,evidence=evidence,angle=angle,
                    avoid=[item.get('hook') for item in recent] if local else (),
                    avoid_bodies=[item['body'] for item in recent if 'body' in item] if local else ())
    plan.update(decision)
    if local:
        if not plan.get('method'):
            if plan['cut']=='clock' and tone=='natural':
                tone='energy'
            for i,cue in enumerate(plan['cues']):
                cue['role']='hook' if not i else 'close' if i==len(plan['cues'])-1 else 'payoff' if i==len(plan['cues'])-2 else 'proof'
    plan.update(performance=profile,tone=tone,tight=not bool(re.search(r'\d+\s*(?:sec|s\b|सेकंड)',brief,re.I)))
    auto_search=local and os.getenv('IFX_SELECTED_MEDIA')!='1' and 'research=off' not in text.lower() and 'search=off' not in text.lower()
    if not page and not stock and not plan.get('method') and 'ledger' not in plan['cues'][0] and auto_search and not ask:
        # Query only a short, public topic from the approved script.
        idea=plan['title']
        if re.fullmatch(r'[A-Za-z0-9 -]{3,68}',idea):
            try:
                from .sources import lookup
                page=lookup(idea)
            except Exception as error:
                print('Optional reference unavailable:',type(error).__name__)
    if page:
        plan['media']=match(page,plan['cues'])
    eligible=(local and not plan.get('method') and not plan.get('media') and 'ledger' not in plan['cues'][0]
              and os.getenv('IFX_SELECTED_MEDIA')!='1' and not url and stock
              and re.search(r'\b(trader|trading|trade|trades|forex|drawdown|revenge trading)\b',brief,re.I))
    if re.search(r'\b(?:must use|require) (?:photos|media|footage)\b',brief,re.I):
        if not eligible and not plan.get('media') and os.getenv('IFX_SELECTED_MEDIA')!='1':
            raise ValueError('No matching source media')
        plan['require_media']=True
    if eligible:
        from .night import direct_cut
        direct_cut(plan,recent)
    return plan
