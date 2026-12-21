"""Single-user Windows installer. All files stay in LocalAppData except the login shortcut."""
from pathlib import Path
import getpass
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/'IFX Studio'
PY=HOME/'venv'/'Scripts'/'python.exe'


def install():
    if sys.version_info[:2]!=(3,12) or sys.maxsize<=2**32:
        raise RuntimeError('Requires 64-bit Python 3.12')
    HOME.mkdir(exist_ok=True)
    package=HOME/'ifx'
    package.mkdir(exist_ok=True)
    for path in (HERE.parent/'ifx').iterdir():
        if path.suffix=='.py' or path.name=='requirements.txt':
            shutil.copy2(path,package/path.name)
    if not PY.exists():
        subprocess.run([sys.executable,'-m','venv',str(HOME/'venv')],check=True)
    subprocess.run([str(PY),'-m','pip','install','--only-binary=:all:','-r','ifx/requirements.txt','pywin32>=308'],cwd=HOME,check=True)
    subprocess.run([str(PY),str(Path(__file__).resolve()),'pair'],cwd=HOME,check=True)


def pair():
    import win32crypt
    import win32com.client
    sys.path.insert(0,str(HOME))
    from ifx.assets import ensure
    from ifx.stage import Stage
    ensure()
    print('Renderer:',Stage(540,960).ctx.info['GL_RENDERER'])
    print('Send /pairwindows to your Telegram bot in a private chat. Paste its full https://...#... code. Never enter your bot token.')
    code=getpass.getpass('Private code (hidden): ').strip()
    result=subprocess.run([str(PY),'-m','ifx.device','--pair'],env={**os.environ,'IFX_PAIR':code},
                          stdout=subprocess.PIPE,check=True)
    encrypted=win32crypt.CryptProtectData(result.stdout.strip(),'IFX device',None,None,None,1)
    (HOME/'device.dat').write_bytes(encrypted)
    shell=win32com.client.Dispatch('WScript.Shell')
    link=shell.CreateShortcut(str(Path(shell.SpecialFolders('Startup'))/'IFX Studio.lnk'))
    link.TargetPath=str(PY)
    link.Arguments='-m ifx.login'
    link.WorkingDirectory=str(HOME)
    link.WindowStyle=7
    link.Save()
    subprocess.Popen([str(PY),'-m','ifx.login'],cwd=HOME,creationflags=subprocess.CREATE_NEW_CONSOLE)
    print('Paired. Starts at login. Close the renderer window to pause. Files:',HOME)


if __name__=='__main__':
    pair() if sys.argv[1:]==['pair'] else install()
