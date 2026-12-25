"""Compile a scene list once so cloud and Windows render the same creative decisions."""
import json
import os
from pathlib import Path
from .director import direct
from .brief import validate_shots


def portable(plan):
    if plan.get('kind')=='custom':
        result={'kind':'custom','shots':[{k:c[k] for k in ('voice','line','visual','hero','first','second')}
                                        for c in plan['cues']], 'target':plan['target'],'method':plan.get('method')}
    else:
        result={'kind':'tradebook','hook':plan['hook']}
    if plan.get('cues') and 'ledger' in plan['cues'][0]:
        result['journal']=True
    for key in ('media','performance','tone','tight','require_media','world','bpm','world_color'):
        if key in plan:
            result[key]=plan[key]
    return dict(result,palette=plan['palette'])


def unpack(data):
    palette=data.get('palette')
    if palette not in ('gold','silver'):
        raise ValueError('Unknown palette')
    if data.get('kind')=='tradebook':
        if data.get('hook') not in ('question','challenge','interrupt'):
            raise ValueError('Unknown hook')
        return direct('hook='+data['hook']+' '+palette)
    if data.get('kind')!='custom' or type(data['target']) is not int or not 18<=data['target']<=60:
        raise ValueError('Invalid master request')
    shots=validate_shots(data)
    media=data.get('media',{})
    if not isinstance(media,dict) or len(media)>7:
        raise ValueError('Invalid media list')
    for key,pair in media.items():
        if (key not in {str(i) for i in range(len(shots)-1)} or not isinstance(pair,list) or len(pair)!=2
            or not isinstance(pair[0],str) or not pair[0].startswith('https://') or len(pair[0])>1000 or type(pair[1])!=bool):
            raise ValueError('Invalid source')
    from .direction import WORLDS
    world=data.get('world')
    if world is not None and world not in WORLDS:
        raise ValueError('Unknown visual world')
    opts={k:data[k] for k in ('media','performance','tone','tight','require_media','world','bpm','world_color') if k in data}
    if world:
        opts['bpm']=WORLDS[world]['bpm']
        opts['world_color']=WORLDS[world]['color']
    if opts.get('performance','male') not in ('male','female','duet') or opts.get('tone','natural') not in ('energy','warm','natural'):
        raise ValueError('Invalid performance')
    if data.get('journal') is True:
        from .journal_cut import plan
        journal=plan()
        if shots!=portable(journal)['shots'] or media:
            raise ValueError('Journal script does not match graphics')
        return dict(journal,**opts)
    return dict(**opts,kind='custom',palette=palette,target=data['target'],method=data.get('method'),cues=[
        dict(shot='scene'+str(i),speed=1.08 if data.get("method")=="calculated_recovery" else 1.04,minimum=1.65,**{k:c[k] for k in
            ('voice','line','visual','hero','first','second')}) for i,c in enumerate(shots)])


def prepare():
    if os.getenv('GITHUB_ACTIONS')=='true':
        event=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf8'))
        brief=event.get('inputs',{}).get('brief') or event['client_payload']['text']
    else:
        brief=os.environ['PROMPT']
    if not isinstance(brief,str) or not 1<=len(brief)<=1800:
        raise ValueError('Invalid brief')
    plan=direct(brief)
    Path('out/ifx').mkdir(parents=True,exist_ok=True)
    Path('out/ifx/plan.json').write_text(json.dumps(plan),encoding='utf8')


def offer():
    import requests
    plan=json.loads(Path('out/ifx/plan.json').read_text(encoding='utf8'))
    base=os.environ.get('CINEMA_WORKER_URL','')
    secret=os.environ.get('PIPELINE_CALLBACK_SECRET')
    if not base.startswith('https://') or not secret:
        return
    res=requests.post(base.rstrip('/')+'/studio/plan',json={'id':os.environ['GITHUB_RUN_ID'],'plan':portable(plan)},
                      headers={'Authorization':'Bearer '+secret},allow_redirects=False,timeout=15)
    if res.status_code!=200:
        raise RuntimeError('Could not offer optional local job')


if __name__=='__main__':
    import sys
    offer() if '--offer' in sys.argv else prepare()
