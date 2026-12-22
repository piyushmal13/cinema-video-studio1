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
    if not (HOME/'insights.csv').exists():
        shutil.copy2(HERE/'insights.csv',HOME/'insights.csv')
    package=HOME/'ifx'
    package.mkdir(exist_ok=True)
    for path in (HERE.parent/'ifx').iterdir():
        if path.suffix in ('.py','.png') or path.name=='requirements.txt':
            shutil.copy2(path,package/path.name)
    if not PY.exists():
        subprocess.run([sys.executable,'-m','venv',str(HOME/'venv')],check=True)
    subprocess.run([str(PY),'-m','pip','install','--only-binary=:all:','-r','ifx/requirements.txt','pywin32>=308',
        'https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.38/llama_cpp_python-0.3.38-py3-none-win_amd64.whl#sha256=8c6a06b7128cd9dff06e9c3d918e6a7a7f95b39554a1bec12e84537df9a4bdf4'],cwd=HOME,check=True)
    subprocess.run([str(PY),str(Path(__file__).resolve()),'pair'],cwd=HOME,check=True)


def pair():
    import win32crypt
    import win32com.client
    sys.path.insert(0,str(HOME))
    from ifx.assets import ensure
    from ifx.stage import Stage
    ensure()
    print('Renderer:',Stage(540,960).ctx.info['GL_RENDERER'])
    shell=win32com.client.Dispatch('WScript.Shell')
    app=shell.CreateShortcut(str(Path(shell.SpecialFolders('Desktop'))/'IFX Film Studio.lnk'))
    app.TargetPath=str(PY.with_name('pythonw.exe'))
    app.Arguments='-m ifx.desktop'
    app.WorkingDirectory=str(HOME)
    app.Save()
    print('Installed IFX Film Studio on your Desktop.')
    if (HOME/'device.dat').is_file() and input('Reuse pairing and start updated worker? [Y/n] ').lower() not in ('n','no'):
        subprocess.Popen([str(PY),'-m','ifx.login'],cwd=HOME,creationflags=subprocess.CREATE_NEW_CONSOLE)
        print('Updated. Use /status in Telegram to check for a recent Windows contact.')
        return
    if input('Also pair Telegram and launch a worker at sign-in? [y/N] ').strip().lower() not in ('y','yes'):
        return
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
