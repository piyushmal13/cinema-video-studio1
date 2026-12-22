"""CPU-only structured planning. No network inference or tool calls."""
from functools import lru_cache
import secrets
import hashlib
import json
import os
from urllib.request import urlopen
from .assets import CACHE

MODEL='Qwen3-4B-Q4_K_M.gguf'
URL='https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/'+MODEL
SHA='7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'


def model_path():
    CACHE.mkdir(exist_ok=True)
    dest=CACHE/MODEL
    if not dest.exists():
        tmp=dest.with_suffix('.partial')
        with urlopen(URL,timeout=180) as remote, tmp.open('wb') as out:
            while chunk:=remote.read(2**20):
                out.write(chunk)
        tmp.replace(dest)
    with dest.open('rb') as fp:
        if hashlib.file_digest(fp,'sha256').hexdigest()!=SHA:
            raise ValueError('Invalid Qwen weights')
    return dest


@lru_cache(1)
def model():
    from llama_cpp import Llama
    threads=min(max(2,(os.cpu_count() or 2)-2),int(os.getenv('IFX_CPU_THREADS','8')))
    context=min(8192,max(4096,int(os.getenv('IFX_QWEN_CONTEXT','7168'))))
    return Llama(model_path=str(model_path()),n_ctx=context,n_threads=threads,n_threads_batch=threads,
                 n_gpu_layers=0,verbose=False,seed=secrets.randbelow(2147483647))


def obj(**props):
    return dict(type='object',properties=props,required=list(props),additionalProperties=False)


def text(length):
    return dict(type='string',minLength=1,maxLength=length)


def schemas(count):
    from .brief import STYLES
    shot=obj(line=text(100),first=text(22),second=text(22),hero=text(10),
             visual=dict(enum=list(STYLES)),
             voice=dict(enum=['am_michael','af_bella']))
    return {
        'intent':obj(audience=text(60),idea=text(150),hooks=dict(type='array',items=text(85),minItems=3,maxItems=3)),
        'draft':obj(title=text(54),palette=dict(enum=['gold','silver']),
                    shots=dict(type='array',items=shot,minItems=count,maxItems=count)),
        'review':obj(reason=text(180),approved=dict(type='boolean'),
                     corrections=dict(type='array',items=text(135),maxItems=3)),
    }


def ask(stage,system,user,count):
    from llama_cpp import LlamaGrammar
    schema=schemas(count)[stage]
    grammar=LlamaGrammar.from_json_schema(json.dumps(schema),verbose=False)
    clean=user.replace('<|','').replace('|>','')[:6000]
    prompt=('<|im_start|>system\n'+system+' Return only the requested JSON. /no_think<|im_end|>\n'
            '<|im_start|>user\n'+clean+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    result=model().create_completion(prompt,grammar=grammar,max_tokens=2800 if stage=='draft' else 470,
                                     temperature=.38,stop=['<|im_end|>'])
    print('Qwen CPU pass:',stage,flush=True)
    return json.loads(result['choices'][0]['text'])
