"""Windows backend selection. Never forward a prompt to a remote host."""
from functools import lru_cache
import http.client
import json
import os
import subprocess
import sys
from pathlib import Path

MODEL='ifx-studio-qwen:local'
PROBE="""import ctypes
ctypes.windll.kernel32.SetErrorMode(3)
from llama_cpp import llama_cpp as lib
lib.llama_backend_init()
lib.llama_backend_free()
"""

def clean_env():
    return {key:value for key,value in os.environ.items()
            if key.upper() not in ('IFX_DEVICE','IFX_PAIR','PROMPT')}


@lru_cache(1)
def native():
    if os.getenv('IFX_PLANNER')=='ollama':
        return False
    if sys.platform!='win32':
        return True
    try:
        result=subprocess.run([sys.executable,'-I','-c',PROBE],timeout=40,env=clean_env(),
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if not result.returncode:
            return True
        print('Native AI probe failed: 0x%08X' % (result.returncode & 0xffffffff),flush=True)
    except (OSError,subprocess.TimeoutExpired):
        print('Native AI probe could not finish.',flush=True)
    return False


def isolated(stage,system,user,count):
    """Hardware faults can occur on the first token even after successful init."""
    result=subprocess.run([sys.executable,'-I','-c',
        'import sys,ctypes; ctypes.windll.kernel32.SetErrorMode(3); '
        'sys.path.insert(0,sys.argv[1]); from ifx.qwen import run_child; run_child()',
        str(Path(__file__).resolve().parents[1])],
        env=clean_env(),input=json.dumps([stage,system,user,count]).encode(),
        timeout=1200,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    if result.returncode:
        print('Native inference failed: 0x%08X' % (result.returncode & 0xffffffff),flush=True)
        raise RuntimeError('Local inference process failed')
    answer=json.loads(result.stdout)
    if not isinstance(answer,dict):
        raise ValueError('Invalid model response')
    return answer


def post(route,data):
    client=http.client.HTTPConnection('127.0.0.1',11434,timeout=1200 if route=='chat' else 10)
    try:
        client.request('POST','/api/'+route,json.dumps(data),{'Content-Type':'application/json'})
        response=client.getresponse()
        if response.status!=200:
            raise ValueError('Local service status %s'%response.status)
        return json.loads(response.read(1048576))
    finally:
        client.close()


@lru_cache(1)
def ready():
    try:
        info=post('show',dict(model=MODEL))
        if (not isinstance(info,dict) or info.get('remote_host') or info.get('remote_model')
                or not isinstance(info.get('details'),dict) or info['details'].get('format')!='gguf'):
            raise ValueError('Expected a local GGUF')
    except (ValueError,OSError,http.client.HTTPException) as err:
        raise RuntimeError('Local planner unavailable. Start Ollama and run Connect-Qwen.cmd once. For a model-free film use journal test research=off.') from err
    return True


def local_chat(stage,system,user,schema):
    ready()
    print('Local Ollama pass:',stage,flush=True)
    data=post('chat',dict(model=MODEL,stream=False,think=False,format=schema,
        messages=[dict(role='system',content=system+' Return only JSON. /no_think'),
                  dict(role='user',content=user.replace('<|','').replace('|>','')[:6000])],
        options=dict(temperature=.38,num_ctx=7168,num_predict=2800 if stage=='draft' else 470),
        keep_alive='1m'))
    if data.get('done') is not True or data.get('done_reason')=='length':
        raise ValueError('Incomplete local answer')
    return json.loads(data['message']['content'])


if __name__=='__main__':
    import tempfile
    from .qwen import model_path
    if sys.argv[1:]==['connect']:
        # Import the already verified local weights. No pulling a second base model.
        import shutil
        executable=shutil.which('ollama.exe' if sys.platform=='win32' else 'ollama')
        if not executable:
            raise RuntimeError('Ollama is missing from PATH. Install and start Ollama, then retry.')
        path=model_path().resolve()
        with tempfile.TemporaryDirectory() as folder:
            spec=Path(folder)/'Modelfile'
            spec.write_text('FROM "'+path.as_posix()+'"\n',encoding='utf8')
            subprocess.run([executable,'create',MODEL,'-f',str(spec)],check=True,
                           timeout=1200,env={**clean_env(),'OLLAMA_HOST':'127.0.0.1:11434'})
        ready()
        if local_chat('intent','Return {"ok":true}.','Check',{'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok']}).get('ok') is not True:
            raise ValueError('Local inference test failed')
        print('Local Qwen answered.')
    elif native():
        print('Native initialization passed.')
    else:
        ready()
        print('Local fallback available.')
