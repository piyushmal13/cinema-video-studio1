"""Single-user Windows installer. All files stay in LocalAppData except the login shortcut."""
from pathlib import Path
import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/'IFX Studio'
PY=HOME/'venv'/'Scripts'/'python.exe'
STATE=HOME/'install-state.json'
STUDIO_VERSION='2026.12.23.4'
LLAMA_WHEEL='https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.38/llama_cpp_python-0.3.38-py3-none-win_amd64.whl#sha256=8c6a06b7128cd9dff06e9c3d918e6a7a7f95b39554a1bec12e84537df9a4bdf4'


def requirements_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configure_shortcuts():
    import win32com.client
    shell=win32com.client.Dispatch('WScript.Shell')
    app=shell.CreateShortcut(str(Path(shell.SpecialFolders('Desktop'))/'IFX Film Studio.lnk'))
    app.TargetPath=str(PY.with_name('pythonw.exe'))
    app.Arguments='-m ifx.desktop'
    app.WorkingDirectory=str(HOME)
    app.Save()
    return shell


def start_worker(shell=None):
    import win32com.client
    shell=shell or win32com.client.Dispatch('WScript.Shell')
    link=shell.CreateShortcut(str(Path(shell.SpecialFolders('Startup'))/'IFX Studio.lnk'))
    background=PY.with_name('pythonw.exe')
    link.TargetPath=str(background)
    link.Arguments='-m ifx.login'
    link.WorkingDirectory=str(HOME)
    link.WindowStyle=7
    link.Save()
    if not (HOME/'worker-paused').exists():
        subprocess.Popen([str(background),'-m','ifx.login'],cwd=HOME,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))


def install():
    if sys.version_info[:2]!=(3,12) or sys.maxsize<=2**32:
        raise RuntimeError('Requires 64-bit Python 3.12')
    if sys.platform=='win32':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenMutexW.restype=ctypes.c_void_p
        handle=kernel.OpenMutexW(0x00100000,False,r'Local\IFXStudioRenderer')
        if handle:
            kernel.CloseHandle(ctypes.c_void_p(handle))
            raise RuntimeError('Stop the Telegram worker in IFX Film Studio or close the old renderer console before updating.')
        if ctypes.get_last_error()!=2:
            raise ctypes.WinError(ctypes.get_last_error())
    HOME.mkdir(exist_ok=True)
    if not (HOME/'insights.csv').exists():
        shutil.copy2(HERE/'insights.csv',HOME/'insights.csv')
    package=HOME/'ifx'
    package.mkdir(exist_ok=True)
    for path in (HERE.parent/'ifx').iterdir():
        if path.suffix in ('.py','.png') or path.name=='requirements.txt':
            shutil.copy2(path,package/path.name)
    requirements=package/'requirements.txt'
    digest=requirements_hash(requirements)
    state={}
    if STATE.is_file():
        try: state=json.loads(STATE.read_text(encoding='utf8'))
        except (OSError,ValueError): state={}
    if not isinstance(state,dict) or not PY.is_file():
        state={}
    if not PY.exists():
        subprocess.run([sys.executable,'-m','venv',str(HOME/'venv')],check=True)
    if state.get('version')!=STUDIO_VERSION or state.get('requirements_sha256')!=digest:
        subprocess.run([str(PY),'-m','pip','install','--only-binary=:all:','-r','ifx/requirements.txt','pywin32>=308',LLAMA_WHEEL],cwd=HOME,check=True)
        temp=STATE.with_suffix('.tmp')
        temp.write_text(json.dumps({'version':STUDIO_VERSION,'requirements_sha256':digest}),encoding='utf8')
        temp.replace(STATE)
    # pywin32, OpenGL and the pairing dependencies live only in the installed venv.
    if Path(sys.executable).resolve()!=PY.resolve():
        subprocess.run([str(PY),str(HERE/'setup.py'),'activate'],cwd=HOME,check=True)
        return
    activate()


def activate():
    try:
        status=subprocess.run([str(PY),'-m','ifx.compat'],cwd=HOME,timeout=70,check=False).returncode
    except (OSError,subprocess.TimeoutExpired):
        status=1
    if status:
        print('AI planning needs attention. Start Ollama and run windows/Connect-Qwen.cmd. '
              'You can still use journal test research=off.')
    shell=configure_shortcuts()
    if (HOME/'device.dat').is_file():
        start_worker(shell)
        print('Updated automatically. Existing Windows pairing was preserved.')
        if (HOME/'worker-paused').exists():
            print('Worker remains stopped. Choose Start in IFX Film Studio when ready.')
        else:
            print('Worker requested in the background. Check IFX Film Studio and /status in Telegram.')
        return
    pair_new(shell)


def pair_new(shell=None):
    import win32crypt
    import win32com.client
    sys.path.insert(0,str(HOME))
    from ifx.assets import ensure
    from ifx.stage import Stage
    ensure()
    print('Renderer:',Stage(540,960).ctx.info['GL_RENDERER'])
    shell=shell or configure_shortcuts()
    print('Send /pairwindows to your Telegram bot in a private chat. Paste its full https://...#... code. Never enter your bot token.')
    code=getpass.getpass('Private code (hidden): ').strip()
    result=subprocess.run([str(PY),'-m','ifx.device','--pair'],env={**os.environ,'IFX_PAIR':code},
                          stdout=subprocess.PIPE,check=True)
    encrypted=win32crypt.CryptProtectData(result.stdout.strip(),'IFX device',None,None,None,1)
    (HOME/'device.dat').write_bytes(encrypted)
    start_worker(shell)
    print('Paired. Use IFX Film Studio to start, stop or check the background worker. Files:',HOME)


if __name__=='__main__':
    if sys.argv[1:]==['activate']:
        activate()
    elif sys.argv[1:]==['pair']:
        pair_new()
    else:
        install()
