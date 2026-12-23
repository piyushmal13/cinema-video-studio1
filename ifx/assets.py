"""Cache only verified, versioned studio dependencies. Never follow a brief URL."""
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'models'
RELEASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
RESOURCES = {
    'kokoro-v1.0.onnx': (RELEASE+'kokoro-v1.0.onnx','7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),
    'voices-v1.0.bin': (RELEASE+'voices-v1.0.bin','bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'),
    'Inter.ttf': ('https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf','29160a80ff49ddcab2c97711247e08b1fab27a484a329ce8b813d820dc559031'),
    'logo.png': ('https://www.ifxtrades.com/logo.png','ff3628dee6aec71234ba0c1fc018e6fa7322c29f43f4417ee225fa073e64f261'),
}


def digest_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def ensure():
    CACHE.mkdir(exist_ok=True)
    for name,(url,digest) in RESOURCES.items():
        path=CACHE/name
        if path.exists() and digest_file(path)==digest:
            continue
        tmp=path.with_suffix('.partial')
        print('Verifying asset:',name,flush=True)
        bundled=Path(__file__).with_name(name)
        for attempt in range(3):
            try:
                if bundled.is_file():
                    shutil.copyfile(bundled,tmp)
                else:
                    req=Request(url,headers={'User-Agent':'IFX-Trades-Studio/1.0'})
                    with urlopen(req,timeout=150) as response, tmp.open('wb') as out:
                        shutil.copyfileobj(response,out,1024*1024)
                if digest_file(tmp)!=digest:
                    raise ValueError(f'Asset changed. Review the source before updating {name}')
                tmp.replace(path)
                break
            except OSError:
                if attempt==2:
                    raise
                time.sleep(3*(attempt+1))


if __name__=='__main__':
    ensure()
