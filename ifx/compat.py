"""Windows backend selection. Never forward a prompt to a remote host."""
from functools import lru_cache
import http.client
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from .assets import CACHE
from .runtime import HIDDEN

# Ollama 0.24 strips :local as a routing suffix when looking up a model.
MODEL='ifx-studio-qwen:q4_k_m'
CONNECTED=CACHE/'.ollama-connected'
HOST='127.0.0.1:11434'
PROBE="""import ctypes
ctypes.windll.kernel32.SetErrorMode(3)
from llama_cpp import llama_cpp as lib
lib.llama_backend_init()
lib.llama_backend_free()
"""

def clean_env():
    return {key:value for key,value in os.environ.items()
            if key.upper() not in ('IFX_DEVICE','IFX_PAIR','PROMPT')}


def failure_status(result):
    # ctypes may convert the CPU fault into an OSError and process exit 1.
    # Never forward child stderr, which can contain model inputs.
    if result.returncode==1 and isinstance(result.stderr,bytes) and b'0xc000001d' in result.stderr.lower():
        return 0xc000001d
    return result.returncode & 0xffffffff


@lru_cache(1)
def native():
    if os.getenv('IFX_PLANNER')=='ollama':
        return False
    if sys.platform!='win32':
        return True
    try:
        result=subprocess.run([sys.executable,'-I','-c',PROBE],timeout=40,env=clean_env(),
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
                              creationflags=HIDDEN)
        if not result.returncode:
            return True
        print('Native AI probe failed: 0x%08X' % failure_status(result),flush=True)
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
        timeout=1200,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=HIDDEN)
    if result.returncode:
        print('Native inference failed: 0x%08X' % failure_status(result),flush=True)
        raise RuntimeError('Local inference process failed')
    answer=json.loads(result.stdout)
    if not isinstance(answer,dict):
        raise ValueError('Invalid model response')
    return answer


def post(route,data):
    client=http.client.HTTPConnection('127.0.0.1',11434,timeout=1200 if route=='generate' else 10)
    try:
        client.request('POST','/api/'+route,json.dumps(data),{'Content-Type':'application/json'})
        response=client.getresponse()
        if response.status!=200:
            raise ValueError('Local service status %s'%response.status)
        return json.loads(response.read(1048576))
    finally:
        client.close()


def model_info(autostart):
    try:
        return post('show',dict(model=MODEL))
    except ConnectionRefusedError:
        # Start only on demand, never during a health check or for an unconfigured PC.
        if (not autostart or sys.platform!='win32' or not CONNECTED.is_file()
                or os.getenv('OLLAMA_HOST','') not in ('',HOST,'http://'+HOST)):
            raise
        exe=shutil.which('ollama.exe')
        if not exe or Path(exe).resolve().parent==Path.cwd():
            raise
        service=subprocess.Popen([exe,'serve'],env={**clean_env(),'OLLAMA_HOST':HOST,'OLLAMA_NO_CLOUD':'1'},
                                 stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL,creationflags=HIDDEN)
    deadline=time.monotonic()+15
    while True:
        time.sleep(.25)
        try:
            return post('show',dict(model=MODEL))
        except ConnectionRefusedError:
            if service.poll() is not None or time.monotonic()>=deadline:
                raise


@lru_cache(1)
def ready(autostart=False):
    try:
        info=model_info(autostart)
        if (not isinstance(info,dict) or info.get('remote_host') or info.get('remote_model')
                or not isinstance(info.get('details'),dict) or info['details'].get('format')!='gguf'):
            raise ValueError('Expected a local GGUF')
    except (ValueError,OSError,http.client.HTTPException) as err:
        raise RuntimeError('Local planner unavailable. Start Ollama and run Connect-Qwen.cmd once. For a model-free film use journal test research=off.') from err
    return True


def local_chat(stage,system,user,schema):
    from .qwen import limits,chat_prompt
    ready(autostart=True)
    threads,context=limits()
    print('Local Ollama pass:',stage,flush=True)
    # An imported GGUF can have only {{ .Prompt }}, dropping chat roles.
    data=post('generate',dict(model=MODEL,stream=False,raw=True,format=schema,
        prompt=chat_prompt(system,user),
        options=dict(temperature=.38,num_thread=threads,num_ctx=context,num_predict=2800 if stage=='draft' else 470),
        # Free the 4B model before voice synthesis, graphics and encoding start.
        keep_alive=0 if stage=='review' else '1m'))
    if data.get('done') is not True or data.get('done_reason')=='length':
        raise ValueError('Incomplete local answer')
    return json.loads(data['response'])


if __name__=='__main__':
    import tempfile
    from .qwen import model_path
    if sys.argv[1:]==['connect']:
        # Import the already verified local weights. No pulling a second base model.
        executable=shutil.which('ollama.exe' if sys.platform=='win32' else 'ollama')
        if not executable:
            raise RuntimeError('Ollama is missing from PATH. Install and start Ollama, then retry.')
        path=model_path().resolve()
        with tempfile.TemporaryDirectory() as folder:
            spec=Path(folder)/'Modelfile'
            spec.write_text('FROM "'+path.as_posix()+'"\n',encoding='utf8')
            subprocess.run([executable,'create',MODEL,'-f',str(spec)],check=True,
                           timeout=1200,env={**clean_env(),'OLLAMA_HOST':HOST})
        if local_chat('intent','Return {"ok":true}.','Check',{'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok']}).get('ok') is not True:
            raise ValueError('Local inference test failed')
        CONNECTED.touch()
        print('Local Qwen answered.')
    elif native():
        print('Native initialization passed.')
    else:
        ready()
        print('Local fallback available.')
