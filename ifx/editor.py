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
    url=re.search(r'https://[^\s<>"]+',text)
    voice=re.search(r'\b(?:voice\s*=\s*)?(female|male|duet|woman|man|two voices)\b',text,re.I)
    profile={'woman':'female','man':'male','two voices':'duet'}.get(voice[1].lower(),voice[1].lower()) if voice else 'male'
    tone='warm' if re.search(r'\b(warm|calm|gentle)\b',text,re.I) else 'energy' if re.search(r'\b(energetic|fast|punchy|energy)\b',text,re.I) else 'natural'
    brief=re.sub(r'\b(?:voice=(?:female|male|duet)|tone=(?:warm|energy|natural))\b','',text,flags=re.I).strip()
    local=os.getenv('IFX_LOCAL_ONLY')=='1'
    from .direction import WORLDS, classify_world
    if local:
        from .direction import choose,remember
        decision,brief,recent=choose(brief)
    else:
        # Cloud renders do not run the local trend/history loop, but they must
        # still receive the same topic-specific visual and audio grammar.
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
    plan=plan_brief(brief,ask,evidence=evidence,angle=angle,
                    avoid=[item.get('hook') for item in recent] if local else ())
    plan.update(decision)
    if local:
        if not plan.get('method'):
            if plan['cut']=='clock' and tone=='natural':
                tone='energy'
            for i,cue in enumerate(plan['cues']):
                cue['role']='hook' if not i else 'close' if i==len(plan['cues'])-1 else 'payoff' if i==len(plan['cues'])-2 else 'proof'
        remember(decision,plan)
    plan.update(performance=profile,tone=tone,tight=not bool(re.search(r'\d+\s*(?:sec|s\b|सेकंड)',brief,re.I)))
    auto_search=local and 'research=off' not in text.lower() and 'search=off' not in text.lower()
    if not page and not plan.get('method') and (auto_search or os.getenv('GITHUB_ACTIONS')=='true') and not ask:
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
    if re.search(r'\b(?:must use|require) (?:photos|media|footage)\b',brief,re.I):
        if not plan.get('media'):
            raise ValueError('No matching source media')
        plan['require_media']=True
    return plan
