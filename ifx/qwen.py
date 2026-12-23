"""CPU-only structured planning. No network inference or tool calls."""
from functools import lru_cache
import secrets
import hashlib
import json
import os
import sys
import subprocess
import tempfile
from urllib.request import urlopen
from pathlib import Path
from .assets import CACHE
from .runtime import cpu_threads

MODEL='Qwen3-4B-Q4_K_M.gguf'
URL='https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/'+MODEL
SHA='7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'


def model_path():
    CACHE.mkdir(exist_ok=True)
    dest=CACHE/MODEL
    if not dest.exists():
        # Never publish a partial or corrupt download. Desktop and worker may race.
        tmp=None
        try:
            checksum=hashlib.sha256()
            with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as out:
                tmp=Path(out.name)
                with urlopen(URL,timeout=180) as remote:
                    while chunk:=remote.read(2**20):
                        checksum.update(chunk)
                        out.write(chunk)
            if checksum.hexdigest()!=SHA:
                raise ValueError('Invalid Qwen download')
            tmp.replace(dest)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
    else:
        with dest.open('rb') as fp:
            if hashlib.file_digest(fp,'sha256').hexdigest()!=SHA:
                raise ValueError('Invalid Qwen weights')
    return dest


def limits():
    """Apply the same desktop headroom and manual caps to both CPU backends."""
    try:
        context=min(8192,max(4096,int(os.getenv('IFX_QWEN_CONTEXT','7168'))))
    except ValueError:
        context=7168
    return int(cpu_threads()),context


@lru_cache(1)
def model():
    from llama_cpp import Llama
    threads,context=limits()
    return Llama(model_path=str(model_path()),n_ctx=context,n_threads=threads,n_threads_batch=threads,
                 n_gpu_layers=0,verbose=False,seed=secrets.randbelow(2147483647))


def obj(**props):
    return dict(type='object',properties=props,required=list(props),additionalProperties=False)


def text(length):
    return dict(type='string',minLength=1,maxLength=length)


def beats(count):
    """Give each shot a distinct narrative job under constrained decoding."""
    middle=['visible_change','cause','comparison','counterexample','consequence','test','result',
            'detail','exception','decision','second_test','finding']
    if not 5<=count<=16:
        raise ValueError('Unsupported story length')
    return ['opening_question','concrete_example',*middle[:count-4],'answer','viewer_action']


def schemas(count):
    from .brief import STYLES
    shot=obj(line=text(100),first=text(22),second=text(22),hero=text(10),
             visual=dict(enum=list(STYLES)),
             voice=dict(enum=['am_michael','af_bella']))
    return {
        'intent':obj(audience=text(60),idea=text(150),hooks=dict(type='array',items=text(85),minItems=3,maxItems=3)),
        'draft':obj(title=text(54),palette=dict(enum=['gold','silver']),
                    **dict.fromkeys(beats(count),shot)),
        'review':obj(reason=text(180),approved=dict(type='boolean'),
                     corrections=dict(type='array',items=text(135),maxItems=3)),
    }


def ask(stage,system,user,count):
    if stage!='draft':
        return _request(stage,system,user,count)
    roles=beats(count)
    system=system.replace('shots (array)', 'one shot object for each named beat')
    system+=' Write each beat exactly once in order: '+', '.join(roles)+'. Each line must add a NEW fact or observation. Never repeat a sentence.'
    result=_request(stage,system,user,count)
    if not isinstance(result,dict) or any(not isinstance(result.get(k),dict) for k in roles):
        raise ValueError('Missing narrative beat')
    return dict(title=result.get('title'),palette=result.get('palette'),shots=[result[k] for k in roles])


def _request(stage,system,user,count):
    from .compat import native,local_chat,isolated
    global _failed
    if sys.platform!='win32':
        return _infer(stage,system,user,count)
    if native() and not _failed:
        try:
            answer=isolated(stage,system,user,count)
            print('Qwen CPU pass:',stage,flush=True)
            return answer
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
            print('Switching to local Ollama:',type(exc).__name__,flush=True)
            _failed=True
    return local_chat(stage,system,user,schemas(count)[stage])


_failed=False


def run_child():
    request=json.load(sys.stdin.buffer)
    answer=_infer(*request)
    sys.stdout.write(json.dumps(answer))


def chat_prompt(system,user):
    clean=user.replace('<|','').replace('|>','')[:6000]
    return ('<|im_start|>system\n'+system+' Return only the requested JSON. /no_think<|im_end|>\n'
            '<|im_start|>user\n'+clean+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')


def _infer(stage,system,user,count):
    from llama_cpp import LlamaGrammar
    schema=schemas(count)[stage]
    grammar=LlamaGrammar.from_json_schema(json.dumps(schema),verbose=False)
    prompt=chat_prompt(system,user)
    result=model().create_completion(prompt,grammar=grammar,max_tokens=2800 if stage=='draft' else 470,
                                     temperature=.38,stop=['<|im_end|>'])
    return json.loads(result['choices'][0]['text'])
