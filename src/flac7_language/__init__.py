"""Entry point for the embedded CPython 3.6 interpreter."""
import os
import sys
import threading
import time
import traceback
from pathlib import Path

STATE = Path(os.environ['LOCALAPPDATA']) / 'FLAC3D7-Language'
controller = None
started = False


def log_error():
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        with (STATE / 'errors.log').open('a', encoding='utf-8') as stream:
            stream.write(time.strftime('%Y-%m-%d %H:%M:%S') + '\n' + traceback.format_exc())
    except OSError:
        pass


def wait_for_host():
    global controller
    try:
        # Importing PySide before the host initializes its DLLs fails on 7.00.126.
        for attempt in range(600):
            if sys.is_finalizing():
                return
            core = sys.modules.get('PySide2.QtCore')
            if hasattr(core, 'QCoreApplication') and hasattr(sys, 'argv'):
                break
            time.sleep(0.2)
        else:
            raise RuntimeError('Timed out waiting for the embedded Qt runtime')
        from .runtime import Controller, C
        app = C.QCoreApplication.instance()
        if app is None or C.QCoreApplication.closingDown():
            return
        controller = Controller()
        controller.moveToThread(app.thread())
        if not C.QMetaObject.invokeMethod(controller, 'attach', C.Qt.QueuedConnection):
            raise RuntimeError('Failed to schedule GUI initialization')
    except Exception:
        log_error()


def start():
    global started
    if started or os.path.basename(sys.executable).lower() != 'flac3d700_gui.exe':
        return
    started = True
    worker = threading.Thread(target=wait_for_host, name='FLAC3D language startup')
    worker.daemon = True
    worker.start()
