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
    return dict(kind='custom',palette=palette,target=data['target'],method=data.get('method'),cues=[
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
