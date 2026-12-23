"""Read-only local verification. Never fetch, claim or submit a job."""
import json
from pathlib import Path
from .assets import ROOT
from .device import failure_code,cpu_threads


def check(root=ROOT):
    print('CPU thread target:',cpu_threads())
    print('Pairing file present:',(root/'device.dat').is_file())
    from .login import describe
    status,active=describe()
    print('Background worker:',status)
    folder=root/'out'/'windows'
    jobs=sorted((p for p in folder.glob('*') if p.is_dir() and p.name.isdigit()),
                key=lambda p:p.stat().st_mtime,reverse=True)
    for job in jobs[:3]:
        try:
            report=json.loads((job/'audit.json').read_text(encoding='utf8'))
            ok=report.get('passed') is True and (job/'final.mp4').is_file()
        except (OSError,ValueError,AttributeError):
            ok=False
        message='Master passed local checks' if ok else failure_code(job,RuntimeError())
        if message=='RuntimeError':
            message='No approved master. Inspect studio.log locally.'
        print('Job',job.name,message)
    if not jobs:
        print('No local jobs yet.')
    print('For actual receipt confirmation compare the job number with /status and the Telegram document.')
    return active


if __name__=='__main__':
    check()
