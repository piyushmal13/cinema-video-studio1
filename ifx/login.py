"""The per-user sign-in worker has no windows, no listener and no remote shell."""
import os
import time
from .assets import ROOT

GUARD=r'Local\IFXStudioRenderer'


def running():
    """Read the live mutex without creating it or trusting stale status files."""
    import win32event
    import pywintypes
    try:
        guard=win32event.OpenMutex(0x00100000,False,GUARD)  # SYNCHRONIZE
    except pywintypes.error as error:
        if error.winerror==2:
            return False
        raise
    guard.Close()
    return True


def report(message):
    # Caller passes only fixed states and numeric job IDs. No briefs, URLs or keys.
    try:
        tmp=ROOT/'worker-state.tmp'
        tmp.write_text(time.strftime('%H:%M:%S')+'  '+message,encoding='utf8')
        tmp.replace(ROOT/'worker-state.txt')
    except OSError:
        pass  # A temporarily locked status file must never retry a delivery.


def describe():
    paused=(ROOT/'worker-paused').exists()
    active=running()
    if not active and paused:
        return 'Stopped. Start to resume automatic sign-in.',False
    if not (ROOT/'device.dat').is_file():
        return 'No pairing found. Run Install.cmd.',active
    if paused:
        return 'Stopping after the current request or job finishes.',True
    try:
        last=(ROOT/'worker-state.txt').read_text(encoding='utf8')[:90]
    except (OSError,UnicodeError):
        last=''
    return ('Running   ' if active else 'Offline   ')+last,active


def main():
    import win32api
    import win32crypt
    import win32event
    guard=win32event.CreateMutex(None,True,GUARD)
    if win32api.GetLastError()==183:
        guard.Close()
        return
    try:
        if (ROOT/'worker-paused').exists():
            return
        report('Starting')
        from .device import run
        blob=(ROOT/'device.dat').read_bytes()
        os.environ['IFX_DEVICE']=win32crypt.CryptUnprotectData(blob,None,None,None,1)[1].decode('ascii')
        run(report)
    except Exception as exc:
        report('Startup or worker error: '+type(exc).__name__)
        raise
    finally:
        os.environ.pop('IFX_DEVICE',None)
        win32event.ReleaseMutex(guard)
        guard.Close()


if __name__=='__main__':
    main()
