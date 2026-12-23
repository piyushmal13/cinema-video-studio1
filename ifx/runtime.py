"""Keep Windows render subprocesses quiet and avoid competing for shared memory."""
from contextlib import contextmanager
import os
import subprocess
import sys

HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


@contextmanager
def render_slot():
    if sys.platform != 'win32':
        yield
        return
    import win32event
    guard = win32event.CreateMutex(None, False, r'Local\IFXStudioRenderSlot')
    try:
        if win32event.WaitForSingleObject(guard, 0) == win32event.WAIT_TIMEOUT:
            print('Waiting for the current local render to finish', flush=True)
            win32event.WaitForSingleObject(guard, win32event.INFINITE)
        try:
            yield
        finally:
            win32event.ReleaseMutex(guard)
    finally:
        guard.Close()


def cpu_threads():
    """Leave two or more logical threads free on typical desktop CPUs."""
    count = getattr(os, 'process_cpu_count', os.cpu_count)() or 2
    available = max(1, count - max(2, count // 8))
    if count <= 12:
        available = min(8, available)
    try:
        return str(max(1, min(available, int(os.getenv('IFX_CPU_THREADS', available)))))
    except ValueError:
        return str(available)


def video_encoder(exe, master, local):
    """Use AMF for local previews only if the installed driver can encode them."""
    if local and not master and sys.platform == 'win32' and os.getenv('IFX_PREVIEW_ENCODER') != 'libx264':
        amf = ['-c:v', 'h264_amf', '-quality', 'quality', '-rc', 'cqp', '-qp_i', '16', '-qp_p', '18']
        try:
            subprocess.run([exe, '-v', 'error', '-f', 'lavfi', '-i', 'color=s=1080x1920:r=30',
                            '-frames:v', '4', *amf, '-f', 'null', '-'], check=True,
                           timeout=12, creationflags=HIDDEN, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return amf
        except (OSError, subprocess.SubprocessError):
            pass
    return ['-c:v', 'libx264', '-threads', cpu_threads(), '-preset', 'slow' if master else 'medium',
            '-crf', '14' if master else '16']
