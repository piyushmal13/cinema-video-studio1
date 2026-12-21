"""Windows login entry point. No open ports. No shell or GitHub job execution."""
import os
from .assets import ROOT


def main():
    import win32api
    import win32crypt
    import win32event
    from .device import run
    guard=win32event.CreateMutex(None,True,'Local\\IFXStudioRenderer')
    if win32api.GetLastError()==183:
        return
    try:
        blob=(ROOT/'device.dat').read_bytes()
        os.environ['IFX_DEVICE']=win32crypt.CryptUnprotectData(blob,None,None,None,1)[1].decode('ascii')
        print('IFX Trades • Windows renderer. Close this window to pause.')
        run()
    finally:
        win32event.ReleaseMutex(guard)


if __name__=='__main__':
    main()
