"""Run one release check in a new GUI process and an empty test directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['baseline', 'patched', 'gui'])
parser.add_argument('--host', required=True, type=Path)
parser.add_argument('--output', required=True, type=Path, help='Use a new result directory')
args = parser.parse_args()
host = args.host.resolve()
if host.name.lower() != 'flac3d700_gui.exe' or not host.is_file():
    parser.error('--host must be the installed FLAC3D 7 GUI')
hook = host.parent / 'python36/Lib/site-packages/flac7_language.pth'
if hook.exists() != (args.mode != 'baseline'):
    parser.error('Selected mode and installed patch state disagree')
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='flac7-ui-test-') as temp:
    work = Path(temp)
    for name in ['gui.py','elastic.f3dat','measure.py']:
        shutil.copyfile(str(here / name), str(work / name))
    report = out / ('gui.json' if args.mode == 'gui' else args.mode + '.json')
    profile = work / 'profile'
    profile.mkdir()
    env = dict(os.environ, LOCALAPPDATA=str(profile), FLAC7_TEST_DIR=str(out), FLAC7_TEST_OUTPUT=str(report),
               FLAC7_TEST_SWITCH='1' if args.mode == 'patched' else '0')
    target = work / ('gui.py' if args.mode == 'gui' else 'elastic.f3dat')
    startup = subprocess.STARTUPINFO()
    startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    proc = subprocess.Popen([str(host), 'call', str(target)], cwd=str(work), env=env,
                            startupinfo=startup)
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if report.exists():
                try:
                    data = json.loads(report.read_text(encoding='utf-8'))
                except ValueError:
                    time.sleep(0.2)
                    continue
                if 'error' in data:
                    raise RuntimeError(data['error'])
                if args.mode != 'gui' or 'residual_translations' in data:
                    print(report)
                    break
            if proc.poll() is not None:
                raise RuntimeError('Test process exited before writing its result')
            time.sleep(0.3)
        else:
            raise TimeoutError('FLAC3D test did not finish within 90 seconds')
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=15)
